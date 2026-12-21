# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements (Draft v0.7, target release 1.15). Let the people who own a policy ask a set of people to read it and confirm that they have, and give them, and their auditors, a trustworthy record of who confirmed, when and how."

## Overview

Teams keep their policies, procedures and handbooks in Outline, but the "please confirm you have read it" step happens in spreadsheets, forms and HR tools, and the evidence drifts away from the text it is about.

This feature lets a policy owner ask an audience (people, groups or everyone in the workspace) to read a published document and confirm that they have. Audience members confirm in Outline or from an email, shift leads record people they briefed in person, and owners follow progress in a report and export evidence for auditors.

The goals, in priority order when they conflict:

1. **Evidence auditors accept.** Each record shows who acknowledged, when, how and exactly what text. Records are kept for seven years and are never edited or deleted.
2. **Private by default.** Who has and has not acknowledged is visible only to the request's owners and workspace admins. Everyone else sees their own status and overall progress.
3. **Policy owners run it themselves**, without a workspace admin, and without gaining powers over the document they do not already hold.
4. **Minimal effort for frontline staff**, who can acknowledge from the email on their phone in under a minute without signing in.
5. **Low noise.** Small edits do not ask people to confirm again, and reminders stop once someone confirms.

Several details of the PRD work against goals 1 to 3 as written. Where that happens this specification follows the goals, and each such decision is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) so reviewers can overrule it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and confirm an acknowledgement in Outline (Priority: P1)

A policy owner opens a published policy, chooses **Request acknowledgement**, picks an audience and a due date, and sends the request. Each audience member sees a banner on the document asking them to confirm, and the request in a **To confirm** list. After reading they press **I've read and understood**, and the banner changes to show when they confirmed.

**Why this priority**: This is the smallest slice that replaces the spreadsheet: a request, an audience and a recorded confirmation tied to the policy text. Everything else builds on it.

**Independent Test**: Start a request on a published document for three people, sign in as one of them, confirm from the banner, and verify that a record exists for that person with the time, method and the version of the text they saw, while the other two remain outstanding.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit, **When** they choose Request acknowledgement, pick people, groups or Everyone, set a due date and send, **Then** an open request exists for that document, and every resolved audience member sees the banner the next time they open it.
2. **Given** the request dialog, **When** the owner changes the audience selection, **Then** a live count shows how many people are in the audience and, separately, how many of them would be given view access to the document.
3. **Given** a draft, a template, an archived document or a document that already has an open request, **When** a user tries to start a request, **Then** the action is unavailable and any direct attempt is rejected with a clear reason.
4. **Given** an audience member with an outstanding request, **When** they open the document, **Then** the banner names who asked, shows the owner's message and the due date, and offers **I've read and understood**.
5. **Given** a request that requires a typed name, **When** the audience member tries to confirm without typing a name, **Then** the confirmation is not recorded and they are asked for their name.
6. **Given** an audience member who has confirmed in the current round, **When** they confirm again by any route, **Then** nothing new is recorded and the original confirmation is shown.
7. **Given** a user who is not in the audience, **When** they open the document, **Then** they see that a request exists and its overall progress, but no confirm button, and any direct attempt to confirm is rejected.
8. **Given** an audience member with outstanding requests, **When** they look at the To confirm list, **Then** each outstanding request is listed with its due date and disappears once confirmed.

---

### User Story 2 - Follow progress in the Report (Priority: P2)

A policy owner or workspace admin opens the **Report** tab next to the document's History and sees one row per audience member with status, date, method, recorded by, typed name and device details. They filter by status, group and method, and nudge everyone outstanding. Everyone else who can read the document sees only overall progress and their own status.

**Why this priority**: Owners need to see who is outstanding to act on the request. It is also where the privacy promise is kept or broken.

**Independent Test**: With a request that has a mix of confirmed and outstanding people, verify that an owner sees every row, and that a reader who is not an owner receives only counts and their own status through every way of reading the request.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner or workspace admin opens the Report tab, **Then** they see one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded by, typed name and device details.
2. **Given** a user who can read the document but is neither an owner nor an admin, **When** they request the document's acknowledgement information by any route (the app, the programmatic interface, assistant tools or live updates), **Then** they receive only the request's basic details, the overall progress counts and their own status and response. They receive no other person's name, status, response or device details.
3. **Given** the Report tab or the banner is open, **When** another person confirms, **Then** the progress count updates without a reload within a few seconds, and only owners and admins receive the details of the new response.
4. **Given** a suspended or deleted audience member, **When** the report is shown, **Then** they appear as Left the workspace, are excluded from the outstanding count, and any response they gave is still shown.
5. **Given** outstanding audience members, **When** an owner chooses Nudge, **Then** each outstanding person who has not already been emailed about this request that day receives a reminder.
6. **Given** a document with closed requests, **When** an owner opens the Report tab, **Then** earlier requests and earlier rounds are listed, collapsed, with their responses.

---

### User Story 3 - Acknowledge from the email without signing in (Priority: P3)

An audience member who rarely signs in receives the request email on their phone. It shows the owner's message, the due date, a short excerpt of the policy, an **Open policy** button and an **Acknowledge** button. Tapping Acknowledge opens a page that names them, shows the full policy text and has one confirm button. Pressing it records the acknowledgement. No sign-in is needed.

**Why this priority**: Frontline staff are the largest audience at three of four design partners and will not sign in. Without this route most of them do not confirm.

**Independent Test**: Send a request to a person, open the email link in a browser with no Outline session, press the confirm button and verify a response is recorded for that person with the method shown as email. Separately, fetch the link without pressing the button and verify nothing is recorded.

**Acceptance Scenarios**:

1. **Given** a newly started request, **When** it is sent, **Then** every audience member receives an email with the subject naming the policy and due date, the owner's message, the due date, an excerpt of up to 600 characters of the policy, Open policy and Acknowledge.
2. **Given** a valid personal link, **When** it is opened with no session, **Then** a page shows whose acknowledgement this is, the full text of the policy and a single confirm control, and nothing has been recorded yet.
3. **Given** that page, **When** the person presses the confirm control, **Then** a response with method email is recorded for the addressee, and the page shows "Thanks, Ana. Your acknowledgement was recorded." followed by the text they confirmed.
4. **Given** a valid personal link, **When** it is fetched automatically (mail security scanner, link preview, prefetch) and no confirm control is pressed, **Then** no response is recorded.
5. **Given** a request that requires a typed name, **When** the person confirms from the email page, **Then** they must type their name before the response is recorded.
6. **Given** the addressee already confirmed in the current round, **When** the link is opened, **Then** the page shows the existing confirmation and the confirmed text, and records nothing.
7. **Given** a link whose request is closed or withdrawn, whose addressee is suspended, deleted or no longer in the audience, or whose workspace has turned the feature off, **When** it is opened, **Then** no policy text is shown, nothing is recorded, and the page explains that the link is no longer active.
8. **Given** a link with a missing, altered or guessed token, **When** it is opened, **Then** the response is identical to that for an unknown link and reveals nothing about the request, the document or the person.
9. **Given** a personal link, **When** it is used, **Then** it gives access to nothing other than the covered policy text and that one confirmation: no signed-in session, no navigation to other documents, no comments, no member names.
10. **Given** an outstanding person, **When** time passes, **Then** they receive reminders 3 days before the due date, on the due date and weekly afterwards, until they confirm or the request closes, and never more than one email per day per request.

---

### User Story 4 - Evidence export for auditors (Priority: P4)

A policy owner chooses **Export evidence** and later receives an email with a download link to a ZIP file. It contains a list of every audience member with their status and the exact version of the policy each of them acknowledged, plus the policy text of each of those versions. The owner hands the file to the auditor.

**Why this priority**: This is what turns the feature into audit evidence, and the stated GA criterion is that an auditor accepts the export without rework.

**Independent Test**: Run a request where one person confirms, the document is then edited, and a second person confirms. Export and verify the two rows reference different versions and that the export contains the text of both.

**Acceptance Scenarios**:

1. **Given** a request, open or closed, **When** an owner chooses Export evidence, **Then** the export is prepared in the background and the person who started it receives an email with a download link when it is ready.
2. **Given** the export, **When** it is opened, **Then** `acknowledgements.csv` has one row per audience member with name, email, status, acknowledged at, method, recorded by, typed name, and the identifier and date of the document version that person acknowledged, and its header states the policy title and last-updated date.
3. **Given** responses recorded against different versions of the document, **When** the export is opened, **Then** it contains the policy text for every version referenced by a row, each identifiable from the row, as well as `policy.pdf` with the document as it reads at the time of export.
4. **Given** a download link for an export, **When** someone other than the person who started it, or someone who has since lost the right to export, tries to use it, **Then** the download is refused.
5. **Given** a policy pack, **When** the export is opened, **Then** each person's status per covered document is included and the text of each covered document is included.

---

### User Story 5 - Record in-person briefings (Priority: P5)

At the morning huddle a charge nurse who manages a group opens the request, chooses **Record in person**, ticks the members of their group who attended and saves. Or they upload the sign-in sheet as a CSV file. Each person is recorded as "In person, recorded by Ana Ruiz".

**Why this priority**: It covers staff who are briefed verbally and never open the email. It depends on requests and reporting being in place.

**Independent Test**: As a manager of a group in the audience, record two group members, then verify both show as confirmed in person with the recorder's name and briefing date, and that an attempt to record a person outside the manager's group is rejected.

**Acceptance Scenarios**:

1. **Given** a user with the Manager role in a group whose members are in the request's audience, and who can open the document, **When** they choose Record in person, **Then** they see the members of the groups they manage who are in the audience, with each one's status, and nobody else.
2. **Given** that list, **When** they tick people and save, **Then** each ticked person has a response with method in person, the recorder's identity and the briefing date (today unless stated).
3. **Given** a group manager, **When** they try to record a person who is not a current member of a group they manage, who is not in the audience, or who is themselves, **Then** nothing is recorded for that person and the reason is reported.
4. **Given** a request sent to Everyone, **When** a group manager records in person, **Then** they can record only members of the groups they manage.
5. **Given** a CSV sign-in sheet with an `email` column and an optional `date` column, **When** a group manager uploads it, **Then** a response is recorded for each row that matches a recordable person, and every other row is reported back as skipped with its row number.
6. **Given** a sheet with more than 2,000 rows, a missing `email` column or a file that is not the uploader's own upload, **When** it is submitted, **Then** it is rejected as a whole and nothing is recorded.
7. **Given** a briefing date in the future or before the current round started, **When** it is submitted, **Then** that entry is rejected.
8. **Given** a person recorded in person, **When** the recording is saved, **Then** that person is told who recorded an acknowledgement on their behalf and for which policy.
9. **Given** a person already confirmed in the current round, **When** they are recorded in person, **Then** the existing response is kept unchanged.

---

### User Story 6 - Manage a request through its life (Priority: P6)

An owner changes the audience or due date of an open request, asks everyone again after a material change, closes it, or withdraws one that was started by mistake. Requests also close on their own 30 days after the due date.

**Why this priority**: Needed for real annual cycles, but a first request can run end to end without it.

**Independent Test**: On a request with some confirmations, edit the document (nothing resets), ask everyone again (everyone outstanding, earlier responses kept), close it (banner and reminders stop, report stays), and withdraw a different request that has responses (it disappears from normal views while its responses remain retrievable by an admin).

**Acceptance Scenarios**:

1. **Given** an open request, **When** a covered document is edited, **Then** no new round starts, no existing response changes, and reminders continue only for people who have not confirmed.
2. **Given** an open request, **When** an owner chooses Ask everyone again, **Then** a new round starts, everyone in the audience becomes outstanding and receives the first email again, and earlier rounds' responses remain in the report under Earlier rounds.
3. **Given** an open request, **When** an owner adds people or groups to the audience, **Then** they are added, receive the first email, and the same access rules apply as when starting a request.
4. **Given** an open request, **When** an owner removes people from the audience, **Then** people who have not responded are removed, and people who have responded stay in the report with their responses.
5. **Given** an open request, **When** an owner chooses Close request, or 30 days pass after the due date, **Then** the request is closed, banners and reminders stop, email links stop working, and the report and export remain available.
6. **Given** a request with no responses in any round, **When** an owner withdraws it, **Then** it is removed and nobody sees a banner, list entry or report row for it.
7. **Given** a request with at least one response, **When** an owner withdraws it, **Then** it disappears from banners, To confirm lists and the document's report history, and its responses are retained unchanged for the retention period and remain retrievable by workspace admins.
8. **Given** a person joins a group that is in the audience of an open request, **When** the change takes effect, **Then** they are added to the audience and receive the first email.
9. **Given** a person leaves a group that is in the audience, **When** the change takes effect, **Then** they stay in the audience if they have responded, and otherwise are removed unless another part of the audience still includes them.

---

### User Story 7 - Policy packs (Priority: P7)

An owner starts a request on the Employee Handbook and chooses to cover its nested documents. Each audience member confirms each covered document, and the banner on each one shows "3 of 13 documents confirmed" with a link to the next.

**Why this priority**: Valuable for handbooks, but single-document requests cover most policies.

**Independent Test**: Start a pack request on a document with three published nested documents, confirm two as an audience member and verify the person is still outstanding overall, then confirm the rest and verify they are confirmed.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner starts a request and chooses to cover them, **Then** the covered set is the document and its published, non-archived nested documents that the owner is allowed to include, and the dialog states how many documents that is and lists any that were left out.
2. **Given** a pack request, **When** an audience member opens any covered document, **Then** the banner shows how many covered documents they have confirmed and links to the next unconfirmed one.
3. **Given** a pack request, **When** a person has confirmed some but not all covered documents, **Then** their overall status is outstanding, and the report shows their status per document.
4. **Given** a pack request, **When** a person uses the email link, **Then** the page lists the covered documents and each one is confirmed separately after its text is shown.
5. **Given** a pack request, **When** a nested document is added, moved away, archived or deleted during a round, **Then** documents that leave the set stop being required and keep their responses, and newly added documents become required from the next round.

---

### User Story 8 - Workspace controls and access for assistants (Priority: P8)

A workspace admin turns the feature on or off in Settings, sees acknowledgement activity in the audit log, and can open the report of any request. People who use an AI assistant connected to Outline can list and read their acknowledgement requests and confirm them, under the same rules as everywhere else.

**Why this priority**: Rollout and governance controls. Required for GA, not for the first working slice.

**Independent Test**: Turn the feature off and verify banners, lists, reminders and email links stop while data remains, then turn it on and verify everything returns. Verify each lifecycle action appears in the audit log.

**Acceptance Scenarios**:

1. **Given** the feature is on by default, **When** an admin turns it off, **Then** banners and To confirm lists are hidden, reminders stop, new requests and confirmations are refused, email links show that the link is not active, and no data is removed.
2. **Given** the feature is turned back on, **When** an open request is viewed, **Then** it behaves as before and reminders resume from the next scheduled slot without sending the ones that were missed.
3. **Given** a workspace on a plan without the feature, or an installation where staged rollout has not enabled it, **When** any acknowledgement action is attempted, **Then** it is unavailable.
4. **Given** any of: start, update, confirm, record in person, ask again, close, withdraw, export, **When** it happens, **Then** an entry is written to the workspace audit log with the actor, the request and, for confirmations, the method.
5. **Given** a workspace admin who cannot open a document, **When** they open that document's request, **Then** they can see the report and close or withdraw the request, but nothing they do reveals the document's text or shares the document.
6. **Given** an assistant connected on behalf of a user, **When** it lists or reads acknowledgement requests, **Then** it receives exactly what that user would see in the app.
7. **Given** an assistant or other programmatic access confirms on behalf of a user, **When** the response is recorded, **Then** the report and the export show that it was made through an integration and not in the app.

---

### Edge Cases

- **Automated link fetching.** Mail gateways, link previews and browser prefetch open every link in an email. Opening the Acknowledge link alone never records anything (User Story 3, scenario 4).
- **Forwarded emails.** A forwarded link still acts only for its addressee, and the page says whose acknowledgement it is before anything is recorded. Forwarding an email so that "whoever is on shift" can confirm is not supported. That case is covered by in-person recording.
- **Shared tablets.** Confirming in the app records the signed-in account. The banner names that account next to the confirm button.
- **Document archived or deleted while a request is open.** The request closes. Its report, responses and the acknowledged text remain available to owners at the time and to admins for the retention period.
- **Document moved or its permissions changed.** The request stays with the document. A person who can no longer open the document is not sent reminders containing its text and cannot confirm until access is restored. They stay in the report as outstanding.
- **Owner loses edit access, leaves or is suspended.** They lose the report and export immediately. Other owners and admins keep managing the request. Export links issued to them stop working.
- **Person in several audience sources** (named directly and through two groups). They appear once in the audience and once in the report.
- **Person joins the workspace while a request to Everyone is open.** They are added to the audience and get the first email.
- **Audience above 10,000 people.** The request is not started, and the dialog shows the limit.
- **Empty audience**, for example a group with no members. The request is not started.
- **Due date in the past** on create or update. Rejected.
- **Two people confirm, or one person confirms twice, at the same moment.** Exactly one response per person, round and document is kept.
- **Ask everyone again pressed twice in quick succession.** One new round, not two.
- **Old emails after a new round.** A link from an earlier round's email opens the page for the current round with the current text. Nothing is recorded until the person confirms on that page.
- **Reminder slots that fall while the feature is off or the request is closed.** Skipped, not sent later.
- **Group in the audience is deleted.** Members who have responded stay. Others are removed unless another part of the audience still includes them.
- **Unmatched rows in a sign-in sheet.** Reported back by row without saying whether the address belongs to some other workspace user.
- **Typed name.** Trimmed, required to be non-empty when the request requires it, limited to a reasonable length, and stored as typed. It is not checked against the account name.
- **Email delivery fails** for an address. The person stays outstanding and visible in the report. Delivery failures do not block the request.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: Users MUST be able to start an acknowledgement request on any published, non-archived document they can edit. Drafts, templates and public share links MUST NOT have requests.
- **FR-002**: A document MUST be covered by at most one open request at a time, whether as the request's own document or as a nested document of a pack. Closed requests MUST stay listed in the document's report history.
- **FR-003**: A request MUST carry an audience (any mix of named people, groups and Everyone in the workspace, which includes members, viewers and guests), a due date (default 14 days ahead, never in the past), an optional message, whether a typed name is required, and whether nested documents are covered.
- **FR-004**: The dialog MUST show a live count of the resolved audience and, separately, of the people who would be given view access, before the request is sent.
- **FR-005**: A request MUST be limited to 10,000 audience members and MUST NOT start with an empty audience.
- **FR-006**: While a request is open the audience MUST follow its sources: people who join an audience group, or join the workspace when the audience is Everyone, are added and receive the first email. People who leave a source stay if they have responded and are otherwise removed unless another source still includes them.
- **FR-007**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, close it and withdraw it.

**Access to covered documents**

- **FR-008**: When a person is added to an audience and cannot yet open a covered document, the system MUST give them view-only access to it, provided the person starting or changing the request is allowed to share that document with others. This applies to people added later through a group or by joining the workspace, and to every covered document of a pack.
- **FR-009**: When the person starting or changing the request is not allowed to share a covered document, the system MUST NOT give anyone access to it. The dialog MUST show how many audience members cannot open the document, and the request MUST proceed only for people who already can, or not at all, at the owner's choice.
- **FR-010**: A pack MUST cover only nested documents that the person starting the request can edit, and FR-008 and FR-009 apply to each of them separately.
- **FR-011**: Access given by a request MUST be view-only, MUST be visible wherever the document's sharing is shown, attributed to the person who started the request, and MUST be removable there like any other share.
- **FR-012**: Access given by a request MUST be removed when the request is withdrawn and when a person is removed from the audience without having responded, unless that person also has access by another route. It is kept when a request closes.
- **FR-013**: Starting or managing a request MUST NOT let anyone read, share or change anything they could not already read, share or change.

**Confirming**

- **FR-014**: Audience members MUST see the banner on every covered document and the request in their To confirm list until they confirm.
- **FR-015**: Only a person in the audience MUST be able to confirm, only for themselves, only on a covered document they can currently open, only while the request is open, and only while their account is active.
- **FR-016**: A confirmation MUST record: the person, the round, the covered document, the method, the time, the typed name when required, the device details (network address and browser) and the exact version of the text that was presented to the person when they confirmed.
- **FR-017**: A person MUST have at most one response per round and covered document. A repeated confirmation MUST change nothing and return the existing response, including when attempts arrive at the same moment.
- **FR-018**: When a typed name is required, a confirmation by any route (app, email page, programmatic) MUST be refused without one.
- **FR-019**: Confirmations made through programmatic access or assistant tools MUST be identifiable as such in the report and export.

**Acknowledging from the email**

- **FR-020**: The request email and every reminder MUST contain the owner's message, the due date, an excerpt of up to 600 characters of the policy, an Open policy button and an Acknowledge button that works without signing in.
- **FR-021**: The Acknowledge link MUST be personal to one audience member of one request, MUST NOT be guessable or derivable from any identifier visible elsewhere, and MUST be checked in a way that does not reveal whether a given link, request or person exists.
- **FR-022**: Opening the Acknowledge link MUST NOT record anything. A response MUST be recorded only after the page has shown whose acknowledgement it is and the policy text, and the person has pressed a confirm control on that page.
- **FR-023**: The link MUST work while the request is open, including across rounds, and MUST stop working, showing no policy text, when the request is closed or withdrawn, the addressee is suspended, deleted or removed from the audience, the addressee can no longer open the document, or the feature is turned off.
- **FR-024**: The link MUST give access only to the text of the covered document or documents and to that person's confirmation. It MUST NOT sign anyone in or expose other documents, comments, people or settings.
- **FR-025**: Attempts to use Acknowledge links MUST be rate limited.
- **FR-026**: The email MUST state that the link is personal and records an acknowledgement in the addressee's name.

**Reminders and notifications**

- **FR-027**: Outstanding audience members MUST receive reminders 3 days before the due date, on the due date and weekly afterwards, until they confirm or the request closes.
- **FR-028**: A person MUST receive at most one acknowledgement email per day per request, counting reminders and nudges, and never the same reminder twice.
- **FR-029**: Owners MUST be able to nudge everyone outstanding, within the limit in FR-028.
- **FR-030**: Request and reminder emails MUST be sent to every outstanding audience member with an active account who can open the document, regardless of their notification settings. They MUST NOT be sent to suspended or deleted users, for closed or withdrawn requests, or while the feature is off.
- **FR-031**: A new request MUST also appear in the person's notifications inbox and follow their settings for in-app and chat delivery.

**In-person briefings**

- **FR-032**: A user with the Manager role in a group MUST be able to record in-person responses only for current members of groups they manage who are in the request's audience, and only if the manager can open the document. They MUST NOT record a response for themselves.
- **FR-033**: When a request's audience is Everyone, FR-032 applies unchanged: managing any group does not allow recording for people outside the groups the manager manages.
- **FR-034**: A group manager MUST see the acknowledgement status of the audience members they are allowed to record, and of nobody else.
- **FR-035**: Group managers MUST be able to record by ticking people in a list or by uploading a CSV sign-in sheet (`email`, optional `date`) of up to 2,000 rows that they uploaded themselves. Rows that do not match a recordable person MUST be skipped and reported back by row, without disclosing whether the address belongs to another workspace user.
- **FR-036**: An in-person response MUST store who recorded it and the briefing date (default today, never in the future, never before the current round started). Its device details MUST be labelled as those of the recorder.
- **FR-037**: A person recorded in person MUST be notified of who recorded the acknowledgement and for which policy.

**Changes and rounds**

- **FR-038**: Ask everyone again MUST start a new round: earlier rounds' responses are kept, everyone in the audience becomes outstanding, the covered set of a pack is refreshed, and the first email is sent again.
- **FR-039**: Edits to a covered document while a request is open MUST NOT start a new round or change existing responses.

**Reporting and privacy**

- **FR-040**: Owners (people who can edit the document) and workspace admins MUST see the Report: every audience member with status, response time, method, recorded by, typed name and device details, for the current round and, collapsed, earlier rounds and earlier requests. Filters: status, group, method.
- **FR-041**: Anyone else who can read the document MUST be given only the request's basic details, the overall progress counts and their own status and response. This MUST be enforced where the data is served, on every route that returns request data (app, programmatic interface, assistant tools, live updates), and not by hiding it in the interface.
- **FR-042**: Progress (for example "212 of 260 confirmed") MUST be shown on the banner and in the Report and update live. Live updates to people who are not owners or admins MUST carry counts only.
- **FR-043**: Suspended and deleted users MUST be shown as Left the workspace, be excluded from the outstanding count, and keep their responses.
- **FR-044**: Workspace admins MUST be able to see the report of, close and withdraw any request in the workspace. Being an admin MUST NOT by itself reveal the text of a document the admin cannot open, including through the email excerpt, the export or the acknowledged versions.

**Evidence and retention**

- **FR-045**: Export evidence MUST produce a ZIP, prepared in the background, with a download link emailed to the person who started it. Only that person, while they are still allowed to export, MUST be able to download it, and the link MUST expire as other workspace exports do.
- **FR-046**: The export MUST contain `acknowledgements.csv` (one row per audience member of the current round: name, email, status, acknowledged at, method, recorded by, typed name, acknowledged version identifier and date, with the policy title and last-updated date in the header), `policy.pdf` (the document as it reads at export time) and the policy text of every version referenced by a row.
- **FR-047**: A response MUST NOT be editable or deletable by anyone through the product once recorded, including owners, admins and the person who gave it.
- **FR-048**: Responses, the audience they belong to and the text of each acknowledged version MUST be retained for at least seven years from the response, including when the request is closed or withdrawn, the document is edited, archived or deleted, old versions of the document are otherwise cleaned up, or the person leaves the workspace. The person's name and email as they were at the time MUST remain readable in the record.
- **FR-049**: Withdrawing a request with no responses MUST remove it. Withdrawing a request with responses MUST hide it from banners, To confirm lists and the document's report history, stop its reminders and links, and keep its responses under FR-048, retrievable by workspace admins.
- **FR-050**: Requests MUST close automatically 30 days after their due date and when their document is archived or deleted. A closed request keeps its report and export, and its banners, reminders and email links stop.

**Workspace controls and logging**

- **FR-051**: The feature MUST be available on Business and Enterprise plans and in every self-hosted edition, be on by default with a workspace setting for admins to turn it off, and be switchable per installation for staged rollout.
- **FR-052**: Turning the feature off MUST hide banners and lists, stop reminders, refuse new requests and confirmations, deactivate email links and keep all data. Owners and admins MUST still be able to view reports and export.
- **FR-053**: Start, update, confirm (with method), record in person, ask again, close, withdraw and export MUST each be written to the workspace audit log. Log entries MUST NOT contain policy text or link secrets.
- **FR-054**: Assistant tools MUST allow listing a user's requests, reading one request and confirming, with exactly the permissions, visibility and validation of the same actions elsewhere.

### Key Entities

- **Acknowledgement request**: One ask on one document. Has a workspace, the document it was started on, whether nested documents are covered, who started it, the audience definition (named people, groups, Everyone), message, typed-name requirement, due date, current round number, and whether it is open, closed or withdrawn.
- **Audience member**: One person in one request's audience. Records how they came to be included (named, through which group, or Everyone) and when, and whether the request gave them access to the document. One per person per request.
- **Response**: One person's acknowledgement of one covered document in one round. Records the method (in the app, from email, in person, through an integration), time, typed name, device details, the exact version of the text acknowledged, and for in-person responses who recorded it and the briefing date. Never changed after it is created.
- **Acknowledged version**: The text of a covered document as it was presented when a response was recorded, kept as long as any response refers to it.
- **Round**: A numbered pass through the audience on the same request. A new round makes everyone outstanding again without removing earlier responses.
- **Evidence export**: A generated file belonging to the person who requested it, with an expiring download link.
- **Personal acknowledgement link**: A secret link in an email tied to one audience member of one request, usable without signing in under the limits in FR-021 to FR-026.

### Decisions that differ from the PRD

Each item below resolves a point where the PRD's design section contradicts its own goals or would weaken the workspace's existing access rules. They are decisions, taken because nobody was available to ask, and they should be confirmed in review.

| # | PRD says | This specification says | Why |
|---|---|---|---|
| D1 | Opening the email Acknowledge link records the acknowledgement immediately (§5.3, §10). | Opening the link shows the person's name and the policy. A confirm press on that page records it (FR-022). | Mail scanners and link previews open every link. Automatic opens would record acknowledgements nobody gave, which defeats G1. The cost is one extra tap and still no sign-in. |
| D2 | A forwarded email should work for "whoever is on shift" (§10). | The link acts only for its addressee, and the page and email say so (FR-021, FR-026). Shared-shift cases use in-person recording. | A record that says "Ana confirmed" when someone else pressed the button is not evidence. |
| D3 | The link token is derived from the audience row identifier and the server secret, like notification read links (§7, §10). | The link must not be guessable or derivable from visible identifiers, must stop working in the cases in FR-023, and attempts are rate limited. How it is built is left to planning. | A notification read link only marks something read. This link creates a compliance record and shows policy text without sign-in, so it needs a higher bar. |
| D4 | Anyone who can edit the document can start a request, and audience members who cannot open it are given view access (FR-4, §7). | Access is given only if the requester is already allowed to share that document, per covered document (FR-008 to FR-013). | In this product editing a document and sharing it are separate rights. Otherwise any editor could publish a restricted document, and every nested document, to the whole workspace including guests by sending a request to Everyone. |
| D5 | Access given by a request is permanent. | It is removed on withdrawal and for people removed before responding (FR-012). | A request sent to Everyone by mistake would otherwise leave the document shared with everyone. |
| D6 | Anyone who can read the document can fetch the request with all responses. The app hides the Report tab. Live updates carry the full response to everyone viewing (§7, §9, §11). | Non-owners receive counts and their own status only, enforced where data is served, including live updates and assistant tools (FR-041, FR-042). | G4. Responses include names, typed names and network addresses of colleagues. |
| D7 | A manager of any group in the audience can record anyone in the audience. For Everyone requests, every group manager counts (§11). | Managers record only current members of groups they manage, never themselves, and see only those people's status (FR-032 to FR-034). | Otherwise one group manager could mark the whole workspace as confirmed. |
| D8 | Withdrawing deletes the request and all its responses (§5.7, §7). | Responses already given are retained and hidden from normal views (FR-049). | G1: nobody deletes an acknowledgement once given, and records stay seven years. |
| D9 | Responses reference the latest saved revision. The export contains the document as it reads at export time (§5.6, §7). | Each response records the exact text presented, that text is retained, and the export includes each acknowledged version alongside the current one (FR-016, FR-046, FR-048). | G1 and the auditor's ask is "who, which version, when". Edits do not reset confirmations, so the current text is often not what people confirmed. |
| D10 | A response is unique per request, round and user (§7) and per request, round, user and document (§8). | Per request, round, user and covered document (FR-017). | Needed for policy packs. Matches the data model section and the leaning in open question 1. |
| D11 | Workspace admins can start, manage and export any request (§11). | Admins see any report and can close or withdraw. Anything that would reveal or share a document's text requires their own access to it (FR-044). | Workspace admins do not automatically read every private collection today. |
| D12 | Assistant tools include confirming (§7). | Kept, but such confirmations are marked as made through an integration (FR-019). | An auditor should be able to tell a person pressing a button from software acting for them. |
| D13 | Not stated. | A person recorded in person is notified (FR-037). | Gives the person a chance to dispute a record made in their name, at the cost of one notification. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner who is not a workspace admin can start a request for a group in under 2 minutes without help from an admin.
- **SC-002**: An audience member who is not signed in can go from opening the email on a phone to a recorded acknowledgement in under 1 minute and no more than 2 taps after opening the email.
- **SC-003**: In frontline design-partner workspaces at least 40% of confirmations are made from the email.
- **SC-004**: Zero acknowledgements are recorded without a deliberate confirm action by a person, verified by automatically fetching every link in 1,000 test emails and observing no responses.
- **SC-005**: For 100% of responses, the export identifies the version of the policy that was acknowledged and contains its text, including after the document has been edited, archived or deleted.
- **SC-006**: 100% of responses recorded remain retrievable and unchanged after closing, withdrawing, document deletion and the person leaving the workspace.
- **SC-007**: In testing every route that returns request data, a reader who is not an owner or admin receives zero details about any other person's status or response.
- **SC-008**: No test case exists in which starting or managing a request gives any person access to a document that the requester was not already allowed to share.
- **SC-009**: Progress shown to people viewing the document reflects a new confirmation within 5 seconds, for requests of up to 10,000 audience members.
- **SC-010**: No person receives more than one acknowledgement email per request per day, and no reminders are sent after a person confirms.
- **SC-011**: An evidence export for a 10,000-person request is delivered within 10 minutes of being requested.
- **SC-012**: At least 3 of 4 design partners run their annual policy cycle with the feature, and the Tallis Payments auditor accepts the export without rework.
- **SC-013**: Median time for a request to reach 90% confirmed is tracked from launch, together with requests started per active workspace, reminder emails per confirmation and exports per closed request.
- **SC-014**: Zero P1 defects open at general availability.

## Assumptions

- **Not a signature.** An acknowledgement is an attestation with an optional typed name. Legally binding e-signatures, quizzes, approval workflows, direct GRC integrations, and requests on drafts, templates or public share links are out of scope.
- **Policy owner means "can edit the document" at the moment of the action.** There is no separate owner list on a request. Someone who loses edit access loses the report.
- **Device details stay visible to owners**, as the PRD describes, and not only to admins. They are personal data and are covered by FR-041.
- **Retention.** Seven years is a minimum counted from each response. Automatic removal after seven years is not part of this release. Deleting the whole workspace removes its records. Keeping a departed person's name and email in the record is assumed to be justified by the workspace's compliance obligations, and workspaces are responsible for their own notices to staff.
- **Mistaken responses cannot be removed.** A wrongly recorded in-person response stays in the record. The remedy is a new round. A dispute or annotation mechanism is a later candidate.
- **Access after close.** Access given by a request is kept when it closes, because the policy still applies to those people. Owners can remove it from the sharing panel.
- **Everyone follows the workspace.** People who join the workspace while a request to Everyone is open are added, by analogy with groups.
- **Pack membership is fixed per round.** The covered set is decided when a round starts. This resolves open question 1 as: overall status requires every covered document, and the report shows per-document status.
- **Excerpt language.** The email excerpt is not translated (open question 2). The rest of the email uses the recipient's language.
- **Export scope.** The CSV lists the current round, as in the PRD. Earlier rounds are available in the Report. Including them in the export is a later candidate.
- **In-person version.** An in-person response references the document's text at the time of recording, not at the briefing date.
- **Old emails after a new round** lead to the current round's page. This is safe because of D1.
- **Email is mandatory.** Request and reminder emails ignore notification preferences, as the PRD requires, because they are how the request reaches people who rarely sign in. They are limited by FR-028 and FR-030.
- **Limits.** 10,000 audience members per request, 2,000 rows per sign-in sheet, one email per person per request per day, 30 days from due date to automatic close, 600-character excerpt.
- **Not in this release.** Comprehension questions, selective re-asking ("only people who confirmed more than N months ago"), Microsoft Teams reminders and Slack beyond the existing chat notification channel.
- **Dependencies.** The feature relies on the product's existing document sharing, groups and group manager role, notifications and email delivery, live updates, background exports, document version history, PDF rendering, workspace settings and audit log.
- **Rollout.** Internal first, design partners from 18 February 2027, all Business and Enterprise workspaces at general availability on 6 April 2027 with release 1.15.
