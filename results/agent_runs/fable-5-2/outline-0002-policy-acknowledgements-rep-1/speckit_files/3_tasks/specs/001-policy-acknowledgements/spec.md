# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements (Draft v0.7, target release 1.15). Let the people who own a policy ask a set of people to read it and confirm that they have, and give them and their auditors a trustworthy record of who confirmed, when and how."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and give an acknowledgement in the app (Priority: P1)

A policy owner opens a published document, chooses **Request acknowledgement**, picks the audience (people, groups, or Everyone in the workspace), sets a due date and an optional message, and sends. Each audience member sees a banner on the document asking them to read and confirm it, finds the request in a **To confirm** list in the sidebar, and presses **I've read and understood**. The banner then shows when they confirmed.

**Why this priority**: This is the core loop. Without it nothing else in the feature has a purpose, and on its own it already replaces the spreadsheet or form that teams use today.

**Independent Test**: An editor starts a request on a published document for two named people. One of them opens the document, confirms, and sees the banner change; the other still sees the request in their To confirm list.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit, **When** they choose Request acknowledgement, pick an audience and a due date and press Send, **Then** the request is open and every audience member sees the banner the next time they open the document.
2. **Given** a draft, a template, or an archived document, **When** a user looks for Request acknowledgement, **Then** the action is not offered and an attempt to start a request is refused.
3. **Given** a document that already has an open request, or is covered by another open request, **When** an owner tries to start another, **Then** it is refused with an explanation.
4. **Given** the audience dialog, **When** the owner adds or removes people, groups or Everyone, **Then** a live count shows how many people will be asked, how many of them will newly be given view access, and how many of those are guests.
5. **Given** an audience member viewing the banner, **When** they press I've read and understood, **Then** their acknowledgement is recorded for the current round and the banner reads "You confirmed on <date>".
6. **Given** a request that requires a typed name, **When** an audience member tries to confirm without typing one, **Then** no acknowledgement is recorded and they are asked for their name.
7. **Given** a person who already confirmed in the current round, **When** they confirm again, **Then** nothing changes and their existing acknowledgement is shown.
8. **Given** a person who can read the document but is not in the audience, **When** they open it, **Then** they see that a request exists and its overall progress, are not offered a confirm button, and cannot record an acknowledgement.
9. **Given** a policy pack (a document and its nested documents), **When** an audience member views any covered document, **Then** the banner shows how many covered documents they have confirmed (for example "3 of 13 documents confirmed") and links to the next unconfirmed one; they count as Confirmed only once every covered document is confirmed.

---

### User Story 2 - Acknowledge from the email without signing in (Priority: P2)

A frontline worker who rarely signs in receives an email about the request. It shows the owner's message, the due date, a short excerpt of the policy, an **Open policy** button and an **Acknowledge** button. Tapping Acknowledge opens a page, with no sign-in, that says whose acknowledgement this is, shows the policy text, and offers a single **I've read and understood** button. Pressing it records the acknowledgement. Reminders arrive until they confirm.

**Why this priority**: Frontline staff at three of the four design partners will not sign in on a phone or shared tablet. Without this path the audience that matters most does not complete requests.

**Independent Test**: Start a request for a person who is signed out everywhere. Open the email on a phone, tap Acknowledge, press the confirm button on the page, and check that the report shows them as Confirmed with method "email".

**Acceptance Scenarios**:

1. **Given** a newly started request, **When** it is sent, **Then** every audience member receives the request email.
2. **Given** a person who is not signed in, **When** they tap Acknowledge in the email and press the confirm button on the page that opens, **Then** an acknowledgement with method "email" is recorded for that person and the page shows "Thanks, <name> — your acknowledgement was recorded" followed by the policy text.
3. **Given** an email link that is merely opened (for example by a mail security scanner, a link preview, or a person who closes the page), **When** nobody presses the confirm button, **Then** no acknowledgement is recorded.
4. **Given** a request that requires a typed name, **When** the person confirms from the email page, **Then** they must type their name there first.
5. **Given** a person who already confirmed in the current round, **When** they open the link again, **Then** the page shows their confirmation and the policy and records nothing new.
6. **Given** a link from an email sent in an earlier round, **When** it is opened after Ask everyone again, **Then** the page shows the policy as it reads now and the acknowledgement, if given, is recorded for the current round.
7. **Given** a request that was closed or withdrawn, a person removed from the audience, a person who was suspended or deleted, or a workspace that turned the feature off, **When** the link is opened, **Then** nothing is recorded and no policy text is shown.
8. **Given** a link that has been altered or made up, **When** it is opened, **Then** nothing is recorded, no policy text is shown, and the page does not reveal whether the request or person exists.
9. **Given** an outstanding audience member, **When** the due date is 3 days away, on the due date, and each week after it, **Then** they receive a reminder, never more than one per day per request, and none after they confirm or the request closes.
10. **Given** the email page is opened in a browser where a different person is signed in, **When** the page loads, **Then** it clearly names the person the link belongs to and neither uses nor changes the signed-in person's session.

---

### User Story 3 - Follow progress and export evidence (Priority: P2)

A policy owner opens the **Report** tab next to the document's History and sees one row per audience member: status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, who recorded it, typed name, and device details. They filter, nudge outstanding people, and export a ZIP of evidence for their auditor.

**Why this priority**: The record is the reason compliance teams want the feature. Stories 1 and 2 collect acknowledgements; this story makes them usable as evidence.

**Independent Test**: With a request where some people have confirmed, an owner opens the Report tab, checks rows and counts, exports evidence, and verifies the file contents. A non-owner who can read the document verifies that they can see only the overall progress and their own status, through the app and through every other way of reading the data.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner or workspace admin opens the Report tab, **Then** they see every audience member with status, acknowledgement time, method, recorded by, typed name and device details for the current round, with earlier rounds collapsed underneath.
2. **Given** a person who can read the document but is neither an owner nor an admin, **When** they request the report or any individual acknowledgement by any means (app, programmatic access, live updates), **Then** they receive only the overall progress and their own status.
3. **Given** someone confirms while others have the document open, **When** the acknowledgement is recorded, **Then** the progress count updates live for everyone viewing, and the new row appears live only for owners and admins.
4. **Given** the Report tab, **When** an owner filters by status, group or method, **Then** only matching rows are shown.
5. **Given** outstanding audience members, **When** an owner presses Nudge, **Then** each outstanding person who has not already been emailed about this request today receives a reminder.
6. **Given** a request, **When** an owner chooses Export evidence, **Then** the export is prepared in the background and the owner is emailed a link that only they can use, after signing in, to download a ZIP containing the acknowledgement list and the policy text.
7. **Given** a policy that was edited after some people confirmed, **When** evidence is exported, **Then** each row identifies the version that person acknowledged and the export contains the text of every version that someone acknowledged, so no row implies agreement to text the person did not see.
8. **Given** a suspended or deleted user in the audience, **When** the report is shown, **Then** they appear as Left the workspace, are not counted as outstanding, and any acknowledgement they gave is still shown.
9. **Given** a typed name or display name that begins with characters a spreadsheet would treat as a formula, **When** the exported list is opened in spreadsheet software, **Then** the value is shown as plain text.

---

### User Story 4 - Record acknowledgements for people briefed in person (Priority: P3)

A shift lead who manages a group briefs their team at the morning huddle. From the request's menu on the document they choose **Record in person**, tick the members of their group who attended, and save. Alternatively they upload the sign-in sheet as a CSV file with an `email` column and an optional `date` column. Each person is recorded as "In person — recorded by <manager>".

**Why this priority**: Important for clinics and depots, but a smaller audience than the first three stories and dependent on them.

**Independent Test**: A manager of a group in the audience records two members as briefed and uploads a sheet containing one group member, one person outside the group, and one unknown email. Only group members who are in the audience are recorded; the other rows are reported back as not recorded.

**Acceptance Scenarios**:

1. **Given** a user who is a manager of a group that is part of the request's audience, **When** they choose Record in person and tick members of that group, **Then** each ticked person gets an acknowledgement with method "in person", the manager's name as recorder, and today as the briefing date.
2. **Given** a group manager, **When** they try to record an acknowledgement for someone who is not a member of a group they manage, or who is not in the audience, **Then** nothing is recorded for that person.
3. **Given** a request sent to Everyone, **When** a group manager records in person, **Then** they can record only for members of the groups they manage.
4. **Given** a user who is not a manager of any group in the audience (including owners and admins who are not group managers), **When** they try to record in person, **Then** it is refused.
5. **Given** a sign-in sheet of up to 2,000 rows, **When** a manager uploads it, **Then** acknowledgements are recorded for eligible rows, and all other rows are reported back as not recorded without revealing whether the email belongs to someone elsewhere in the workspace.
6. **Given** a sheet with more than 2,000 rows, a missing `email` column, or a briefing date in the future or before the current round began, **When** it is uploaded, **Then** the offending sheet or rows are rejected with a clear reason and nothing is recorded for them.
7. **Given** a person recorded in person, **When** the record is saved, **Then** that person is told that an acknowledgement was recorded for them and by whom.
8. **Given** a person who already confirmed in the current round, **When** a manager ticks them, **Then** their existing acknowledgement is unchanged.

---

### User Story 5 - Manage a request over its life (Priority: P3)

An owner changes the audience or due date of an open request, asks everyone again after a material change, closes the request, or withdraws one started by mistake. Small edits to the policy do not reset anyone.

**Why this priority**: Needed for a full annual cycle, but teams can run a first request without it.

**Independent Test**: On an open request with some confirmations: edit the document and verify nothing resets; ask everyone again and verify a new round starts with earlier responses kept; close it and verify banners and reminders stop while the report stays.

**Acceptance Scenarios**:

1. **Given** an open request, **When** a covered document is edited, **Then** no new round starts, existing acknowledgements are unchanged, and reminders continue only for people who have not confirmed.
2. **Given** an open request, **When** an owner chooses Ask everyone again, **Then** a new round starts, everyone in the audience becomes outstanding and receives a new email, and acknowledgements from earlier rounds remain in the report under Earlier rounds.
3. **Given** an open request, **When** an owner changes the due date, **Then** statuses and the reminder schedule follow the new date.
4. **Given** an open request whose audience includes a group, **When** someone joins that group, **Then** they are added to the audience, given view access where permitted, and sent the first email; **When** someone leaves the group, **Then** they stay in the audience if they already confirmed and are otherwise removed.
5. **Given** an open request, **When** 30 days have passed since the due date or an owner chooses Close request, **Then** the request is closed: banners, To confirm entries, reminders and email links stop, and the report and export remain available.
6. **Given** a request with no acknowledgements yet, **When** an owner withdraws it, **Then** the request disappears for everyone and any view access it gave is taken back.
7. **Given** a request where at least one acknowledgement has been given, **When** an owner withdraws it, **Then** banners, To confirm entries, reminders and email links stop, view access it gave is taken back, the request no longer appears as an active request, and the acknowledgements already given are kept and remain available to owners and admins, labelled as belonging to a withdrawn request.
8. **Given** a document with an open request, **When** the document is archived, deleted or unpublished, **Then** the request closes and its records are kept.

---

### User Story 6 - Workspace control (Priority: P3)

A workspace admin sees all requests and their reports, and can turn the feature off for the workspace under Settings → Features.

**Why this priority**: Governance and rollout control; not required for a team to get value.

**Independent Test**: An admin turns the feature off and verifies that banners disappear, reminders stop, new requests and confirmations are refused by every route, and existing records can still be viewed and exported; turning it back on restores open requests.

**Acceptance Scenarios**:

1. **Given** the feature is on (the default), **When** an admin turns it off, **Then** banners and To confirm entries are hidden, reminders stop, and starting requests, confirming, recording in person and email links are all refused, while existing records stay intact and can be viewed and exported by owners and admins.
2. **Given** a workspace on a plan that does not include the feature, or an installation where the feature has not been enabled, **When** anyone tries to use it, **Then** it is not offered and attempts are refused.
3. **Given** a workspace admin who cannot read a particular policy document, **When** they open its report, **Then** they see the audience and statuses but cannot obtain the policy text through the report or the export.

---

### Edge Cases

- **Audience too large**: An audience that resolves to more than 10,000 people is refused before anything is sent, with the count shown.
- **Requester may not share the document**: Someone who can edit a document but is not allowed to share it with others can still start a request, but only for people who can already open every covered document. The dialog lists who would be left out and why.
- **Nested documents added later**: A document that is moved or created under a policy pack after the request starts is not covered and is not shared with the audience. It becomes covered only if an owner asks everyone again and it qualifies at that time.
- **Covered nested document removed**: If a covered nested document is archived, deleted or moved out, it no longer counts towards anyone's completion; acknowledgements already given for it are kept.
- **Person joins a group but cannot be given access**: They are not asked to confirm; owners see them listed as needing access.
- **Person removed from the audience after confirming**: Their acknowledgement and their row stay in the report.
- **Owner loses edit access or leaves**: The request stays open and is managed by whoever can edit the document now, and by workspace admins. Export links already emailed to the former owner stop working.
- **Mistaken in-person record**: It cannot be edited or removed. The person is notified, and the owner can ask everyone again.
- **Simultaneous confirmation** (for example the app and the email page at the same moment, or a person and their manager): exactly one acknowledgement is kept for that person, round and document.
- **Email forwarded to someone else**: The link can only ever record an acknowledgement for the person it was sent to, the page names that person before anything is recorded, and the record is labelled as given from email so reviewers can weigh it accordingly.
- **Requester is in their own audience**: They confirm like anyone else.
- **Due date**: Must be in the future when set and no more than one year away.
- **Document permanently deleted or person deleted after confirming**: The record still shows who acknowledged, what text, when and how.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: Users MUST be able to start an acknowledgement request on any published, non-archived document they can edit. Drafts, templates and archived or deleted documents MUST NOT have requests. Workspace admins MUST be able to start and manage requests on documents they can read.
- **FR-002**: A request MUST have an audience, a due date (default 14 days ahead, in the future, at most one year ahead), an optional plain-text message of at most 1,000 characters, a choice of whether a typed name is required, and, for documents with nested documents, a choice of whether nested documents are covered (a "policy pack").
- **FR-003**: A document MUST be covered by at most one open request at a time, whether directly or as a nested document of a pack. Closed requests MUST remain listed in the document's report history.
- **FR-004**: The audience MUST be a mix of individually named people, groups, and Everyone in the workspace (members, viewers and guests), limited to active users and groups of the same workspace, and to at most 10,000 people per request.
- **FR-005**: Before sending, the system MUST show the requester how many people will be asked, how many will newly be given view access, and how many of those are guests.
- **FR-006**: While a request is open, group audiences MUST be kept up to date: people who join an audience group are added and sent the first email; people who leave stay if they have confirmed in the current round and are otherwise removed.
- **FR-007**: The set of covered documents of a policy pack MUST be fixed when the request starts and refreshed only when a new round starts. It MUST include only nested documents that are published and not archived, and on which the requester could start a request themselves; excluded nested documents MUST be listed to the requester before sending.
- **FR-008**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, close it and withdraw it.

**Access given by a request**

- **FR-009**: An audience member who cannot yet open a covered document MUST be given view-only access to it when they are added to the request, provided the person who started or last changed the audience is permitted to share that document at that moment. This applies to people added later through a group and to every covered nested document.
- **FR-010**: When that condition is not met, the system MUST NOT give access and MUST NOT ask the person to confirm; the people left out MUST be shown to the requester before sending and to owners in the report afterwards.
- **FR-011**: A request MUST never give more than view access, MUST never give access to documents that are not covered, and access given by a request MUST be visible in the document's sharing panel and identifiable as coming from the request.
- **FR-012**: Access given by a request MUST be taken back when the request is withdrawn and when a person is removed from the audience before confirming, unless the person has access by other means. Access MUST be kept when a request closes normally.

**Confirming**

- **FR-013**: Audience members MUST see the banner on every covered document and the request in their To confirm list until they have confirmed every covered document in the current round.
- **FR-014**: Only a person in the request's audience MUST be able to confirm, only for themselves, only for a covered document, and only while the request is open, the feature is on, and their account is active.
- **FR-015**: Each acknowledgement MUST record the person, the request and round, the covered document, the exact content version the person was shown, the time, the method (app, email or in person), the typed name where given, and the address and device details of the device that submitted it.
- **FR-016**: When a request requires a typed name, an acknowledgement by the app or email method MUST NOT be recorded without one (non-empty, at most 255 characters).
- **FR-017**: A person MUST have at most one acknowledgement per round and covered document, including when confirmations arrive at the same moment; a repeat MUST change nothing and return the existing acknowledgement.
- **FR-018**: An acknowledgement MUST result from a deliberate action by the person in the app or on the email page. Automated access (API keys, connected applications and AI assistant tools) MUST be able to list and read requests within the same visibility rules as the person they act for, and MUST NOT be able to record a confirmation.

**Email**

- **FR-019**: The system MUST send a request email to each audience member when they are added in a round, and reminders 3 days before the due date, on the due date, and weekly afterwards, until the person confirms or the request closes. A person MUST receive at most one reminder per request per day, including nudges, and each reminder MUST be sent at most once.
- **FR-020**: Before each send the system MUST check that the request is still open, the feature is on, the recipient is still outstanding and their account is active, and MUST skip the email otherwise.
- **FR-021**: Request and reminder emails MUST show the requester's name, the message, the due date, the first 600 characters of the policy, an Open policy button and an Acknowledge button, and MUST be sent regardless of the recipient's notification preferences. They MUST be sent only to the recipient's own registered email address.
- **FR-022**: The Acknowledge link MUST work without sign-in, MUST be specific to one person and one request, and MUST be impossible to guess or to derive for another person or request.
- **FR-023**: Opening the Acknowledge link MUST NOT by itself record anything. It MUST show a page that names the person, shows the current text of the covered document(s), and records an acknowledgement with method "email" only when the person presses the confirm button (after entering a typed name when required). For a policy pack, each covered document MUST be shown and confirmed individually on that page.
- **FR-024**: The Acknowledge link MUST stop working (record nothing and show no policy text) when the request is closed or withdrawn, the person is no longer in the audience, the person's account is suspended or deleted, the document is archived or deleted, or the feature is off. Failure responses MUST NOT reveal whether a request or person exists.
- **FR-025**: The email page MUST show only the covered document text and the confirmation. It MUST NOT offer editing, comments, history, navigation to other workspace content, or information about other people, and MUST NOT sign the visitor in or alter an existing session.
- **FR-026**: Audience members MUST also receive an in-app notification for a new request, which follows their notification settings for in-app and chat delivery. Notifications delivered outside the person's own email MUST NOT contain the personal Acknowledge link.

**In-person briefings**

- **FR-027**: A user who manages a group that is part of the request's audience MUST be able to record acknowledgements with method "in person" for members of the groups they manage who are in the audience, by ticking them in a list or by uploading a CSV sign-in sheet. For a request sent to Everyone, every group counts as part of the audience, and the same limit to the manager's own group members applies.
- **FR-028**: In-person recording MUST be refused for people outside the manager's groups or outside the audience, and for the manager themselves.
- **FR-029**: The list a group manager picks from MUST contain only audience members of the groups they manage and MUST NOT reveal other people's acknowledgement details.
- **FR-030**: A sign-in sheet MUST have an `email` column and may have a `date` column, MUST be a file uploaded by the same manager, and MUST contain at most 2,000 rows. Rows that are not eligible MUST be skipped and reported back with a single uniform reason that does not disclose whether the email belongs to a workspace user.
- **FR-031**: In-person acknowledgements MUST store who recorded them and the briefing date (today by default; not in the future and not before the current round began). Device details on such records MUST be attributed to the recorder, not to the person briefed.
- **FR-032**: A person for whom an acknowledgement is recorded in person MUST be notified of it and of who recorded it.

**Rounds and changes**

- **FR-033**: Ask everyone again MUST start a new round on the same request: acknowledgements of earlier rounds are kept unchanged, everyone in the audience becomes outstanding, and the first email is sent again.
- **FR-034**: Edits to a covered document MUST NOT start a new round or change existing acknowledgements.
- **FR-035**: A request MUST close automatically 30 days after its due date, when an owner closes it, and when its document is archived, deleted or unpublished. A closed request keeps its report and export and cannot be reopened.
- **FR-036**: Withdrawing MUST remove a request entirely only if no acknowledgement has been given on it. Otherwise withdrawing MUST retire the request (no banners, list entries, reminders or working email links; request-given access taken back) while keeping every acknowledgement and showing the request to owners and admins as withdrawn.

**Record integrity and retention**

- **FR-037**: Once given, an acknowledgement MUST NOT be editable or deletable by any user, including owners and workspace admins, through any part of the product.
- **FR-038**: Acknowledgement records MUST be kept for at least seven years after the request closes, and MUST remain complete — who, which text, when, how — even if the document is archived or permanently deleted, later edited, or the person is suspended or deleted.

**Report and evidence**

- **FR-039**: Owners (anyone who can currently edit the request's document) and workspace admins MUST see the Report tab: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), acknowledgement time, method, recorded by, typed name, device details, and for packs the per-document detail, for the current round and, collapsed, for earlier rounds, with filters for status, group and method.
- **FR-040**: Everyone else who can read the document MUST be able to see that a request exists, its message and due date, the overall progress, and their own status — and nothing about any other individual. This MUST be enforced wherever the data is served (app, programmatic access, assistant tools, live updates, notifications), not only by hiding it on screen.
- **FR-041**: Progress (for example "212 of 260 confirmed") MUST be shown on the banner and in the Report tab and MUST update live as people confirm. Live updates to people who are not owners or admins MUST carry only the counts.
- **FR-042**: Suspended and deleted users MUST be shown as Left the workspace, MUST drop out of the outstanding and total counts used for progress unless they confirmed, and MUST keep their acknowledgements.
- **FR-043**: Nudge MUST send a reminder to every outstanding audience member, subject to the one-per-day limit in FR-019.
- **FR-044**: Export evidence MUST be available to owners and admins for open, closed and withdrawn requests, MUST be prepared in the background, and MUST email the person who asked a download link that works only for that person while signed in and while they are still entitled to the export.
- **FR-045**: The evidence export MUST contain an acknowledgement list with one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name, and the version acknowledged), headed by the policy title and last-updated date; the policy text as it reads at the time of export; and the text of every other version that an acknowledgement in the export refers to. Earlier rounds MUST be included, clearly separated from the current round. Device details MUST NOT be included.
- **FR-046**: Policy text MUST be included in an export only when the person exporting can read the document.
- **FR-047**: Values in the exported list MUST be written so that spreadsheet software treats them as plain text.

**Workspace control and audit**

- **FR-048**: The feature MUST be available to workspaces on the Business and Enterprise plans and to all self-hosted installations, MUST be on by default, and MUST be switchable off by workspace admins in Settings → Features. It MUST also be possible for the service operator to enable it per installation for a staged rollout.
- **FR-049**: When the feature is off or unavailable, the system MUST refuse to start or change requests, record acknowledgements by any method, send emails, or serve email links, and MUST keep all existing data viewable and exportable by owners and admins.
- **FR-050**: Starting, updating, confirming (with method), recording in person (with the recorder as actor), asking again, closing, withdrawing and exporting MUST each be written to the workspace audit log.
- **FR-051**: The system MUST limit how often one person can start requests, nudge, and upload sign-in sheets, and how often email links can be tried, so the feature cannot be used to flood people with email or to guess links.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: An owner's ask on one document (optionally with its nested documents). Holds the requester, audience definition, message, due date, typed-name setting, current round, and state (open, closed, withdrawn). Belongs to one workspace.
- **Audience member**: One person who is asked on a request, with how they came to be in the audience (named, through a group, through Everyone), when they were added, and whether the request gave them access.
- **Covered document**: A document a request asks people to confirm — the request's own document, plus its qualifying nested documents for a pack.
- **Acknowledgement (response)**: One person's confirmation of one covered document in one round: when, by which method, the exact content version shown, typed name, who recorded it and the briefing date for in-person records, and device details. Never changed after creation, and self-sufficient as evidence when the document or person is later removed.
- **Round**: A numbered pass over the audience. A request starts at round 1; Ask everyone again starts the next.
- **Evidence export**: A downloadable package of the acknowledgement list and the policy text, produced on request for an owner or admin.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An audience member who is signed out can go from opening the email on a phone to a recorded acknowledgement in under one minute, without entering a password.
- **SC-002**: A policy owner who is not a workspace admin can start a request for a group in under two minutes without help from an admin.
- **SC-003**: In frontline workspaces, at least 40% of acknowledgements are given from the email.
- **SC-004**: For 100% of acknowledgements, the record identifies the person, the time, the method and the exact text acknowledged, and continues to do so after the document or the person's account is deleted.
- **SC-005**: No acknowledgement is recorded without a deliberate action by the person or a group manager entitled to record for them: in testing, opening every email link automatically without pressing confirm produces zero acknowledgements.
- **SC-006**: A person who is neither an owner nor a workspace admin can obtain no information about another individual's acknowledgement status or details through any part of the product.
- **SC-007**: No person gains access to a document through a request that the requester was not permitted to share, and 100% of access given by a withdrawn request is taken back.
- **SC-008**: Progress shown to people viewing the document reflects a new acknowledgement within 5 seconds.
- **SC-009**: Nobody receives more than one reminder per request per day, and nobody receives a reminder after confirming.
- **SC-010**: An evidence export for a request with 10,000 audience members is ready within 10 minutes, and an auditor at a design partner accepts it without manual rework.
- **SC-011**: At least 3 of the 4 design partners run their annual policy cycle with the feature, with a median time to 90% confirmed that is shorter than their previous cycle.

## Assumptions

**Decisions that differ from the PRD.** The PRD's goals conflict with parts of its own flow and system-design sections. Nobody was available to ask, so each conflict was resolved in favour of the stated goals (G1 trustworthy evidence, G4 private by default) and is recorded here for review.

- **Withdrawing does not delete acknowledgements.** The PRD says withdrawing removes the request together with its responses, while G1 says nobody deletes an acknowledgement once given and records stay seven years. Decision: a request with no acknowledgements is removed outright; one with acknowledgements is retired from view and its records kept (FR-036). The purpose of withdrawing — no stale banner or confusing active row — is still met.
- **The email Acknowledge button needs one further press.** The PRD has the link record immediately when opened. Mail security scanners and link previews open links automatically, which would create acknowledgements nobody gave, and a link that records on opening cannot collect a required typed name. Decision: the link opens a no-sign-in page with a single confirm button (FR-023). This still meets G2.
- **Email links are not built like the existing notification read links.** That scheme was designed for marking a notification as read. Here the link stands in for a person's attestation and shows policy text, so the spec requires links that cannot be guessed or derived (FR-022) and that stop working when the person, request or feature no longer qualifies (FR-024), and leaves the mechanism to planning. The PRD's rule that the first email keeps working while the request is open is kept.
- **Forwarded emails.** The PRD wants the button to keep working when a reminder is forwarded to a personal address or a shared tablet mailbox. The link stays usable without sign-in, but it can only record for the person it was sent to and the page says so before confirming. It cannot acknowledge for whoever happens to open it. Staff at a shared tablet each use their own email, or the group manager records them in person.
- **Individual acknowledgements go only to owners and admins.** The PRD has the request lookup return all responses to anyone who can read the document, with the app hiding the Report tab, and has live updates carry each new response to everyone viewing the document. Both would disclose who confirmed, typed names and device details to every reader, against G4. Decision: FR-040 and FR-041.
- **Automatic access is bounded by the requester's right to share.** In this product, people who can edit a document cannot always share it. Giving view access to the whole audience, including guests and every nested document, on the word of any editor would bypass that. Decision: FR-009 and FR-010; access is taken back on withdrawal (FR-012), which the PRD does not mention but its own example (sent to Everyone by mistake) requires.
- **Group managers record only for their own group members.** The PRD lets a manager of any group in the audience — and of any group at all when the audience is Everyone — record for people in the audience. Decision: limited to members of groups the manager manages (FR-027, FR-028).
- **No confirmation by assistant tools or API keys.** The PRD lists a `confirm_acknowledgement` assistant tool. An acknowledgement is a personal statement that someone read and understood a policy, so it is not recorded by automation acting for them (FR-018). The listing and lookup tools remain, under the same visibility rules.
- **Evidence shows the version each person acknowledged.** The PRD exports only the policy as it reads at export time, although edits do not reset confirmations. That would present people as having acknowledged text written after they confirmed. Decision: FR-045. The record also refers to the exact content shown rather than the latest saved history entry, because history entries are saved with a delay after edits.
- **Response uniqueness.** The PRD states it both per (request, round, person) and per (request, round, person, document). The second is used, as packs need one acknowledgement per document.

**Other assumptions**

- Policy pack status follows the PRD's leaning: a person is Confirmed when every covered document is confirmed; the report shows per-document detail.
- The email excerpt is not translated; it is sent in the document's language.
- Device details (address and browser) are shown to owners and admins in the report as the PRD specifies, and are left out of the export. Whether they should be limited to admins or kept for a shorter time is a privacy question for review.
- Keeping a person's name and email in records after they leave is treated as necessary for the compliance purpose; records are removed with the workspace if the whole workspace is deleted, and may be removed after the seven-year period.
- Access given by a request is kept when the request closes normally, since people should be able to reread what they confirmed.
- At a new round, people who are no longer in the audience by any source (for example they left the group) are dropped rather than asked again.
- Workspace admins can see every request's report, but, as elsewhere in the product, being an admin does not by itself give access to the text of documents they cannot read.
- Correcting an acknowledgement recorded in error (for example the wrong person ticked) is out of scope for this release beyond notifying the person.
- Out of scope, as in the PRD: legally binding e-signatures, quizzes, requests on drafts, templates or public share links, approval workflows, direct pushes to compliance tools, partial re-asking by age of confirmation, and chat-platform reminders beyond the existing notification channel.
- The feature reuses the product's existing sharing, groups, notifications, email, live update, audit log and background export capabilities.
- The numeric limits not given in the PRD (message length, typed-name length, maximum due date, timing in SC-002, SC-008 and SC-010) are working defaults that planning may adjust.
