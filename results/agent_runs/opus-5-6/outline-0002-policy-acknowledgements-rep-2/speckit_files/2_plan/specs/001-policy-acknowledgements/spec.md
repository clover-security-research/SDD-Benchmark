# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements, Draft v0.7 (7 December 2026), target release 1.15. Let the people who own a policy ask a set of people to read it and confirm that they have, and give them, and their auditors, a trustworthy record of who confirmed, when and how."

Where the PRD contradicts itself, or conflicts with how the product works today, this specification states one behavior and records the reason under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

**Terms**

- **Policy owner**: a workspace member or admin, not a viewer or guest, who can edit the document a request was started on.
- **Covered document**: the document a request was started on and, for a policy pack, the nested documents included in it.
- **Round**: one cycle of asking the audience. A request starts in round 1, and *Ask everyone again* starts the next.
- **Policy version**: the exact title and content of a covered document at a point in time.
- **Group manager**: a user who holds the *Manager* role in a group.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and confirm in Outline (Priority: P1)

A policy owner opens a published policy, chooses **Request acknowledgement**, picks people, groups or Everyone, sets a due date and sends it. Each audience member sees a banner on the document and an entry in their **To confirm** list, reads the policy and presses **I've read and understood**. The owner sees who has confirmed in the **Report** tab.

**Why this priority**: This is the smallest slice that replaces spreadsheets and forms: a request, a confirmation and a private record.

**Independent Test**: As a non-admin editor, start a request for three people. Confirm as one of them, then check the owner's report, the confirmer's banner and what an uninvolved reader sees.

**Acceptance Scenarios**:

1. **Given** a published document and a member who can edit it, **When** they send a request to two people and one group, **Then** each distinct person is in the audience once and the count shown before sending matches.
2. **Given** an outstanding audience member, **When** they open the document, **Then** the banner shows who asked, the due date, the message and overall progress, and the request is in their To confirm list.
3. **Given** a person viewing the policy, **When** they press **I've read and understood**, **Then** one confirmation is recorded with the time, method and policy version they were shown, the banner reads "You confirmed on [date]" and the request leaves their To confirm list.
4. **Given** a request that requires a typed name, **When** a person confirms without entering one, **Then** nothing is recorded and they are asked for it.
5. **Given** a person who already confirmed this round, **When** they confirm again by any method, **Then** the original confirmation is returned unchanged.
6. **Given** a reader who is not a policy owner or admin, **When** they use any screen, live update, activity history, API or assistant tool, **Then** they get only their own status and overall progress, never another person's status or details.
7. **Given** a draft, template, archived document or a document with an open request, **When** an owner tries to start a request, **Then** it is refused with the reason.
8. **Given** a guest or viewer with edit access to a document, **When** they try to start or manage a request or open its report, **Then** they are refused.

---

### User Story 2 - Acknowledge from the email without signing in (Priority: P1)

A store employee opens the request email on their phone and taps **Acknowledge**. A page addressed to them shows the policy. They press **I've read and understood** and see that it was recorded, without signing in.

**Why this priority**: Frontline staff rarely sign in. Without this, the largest audiences cannot take part.

**Independent Test**: From a signed-out phone browser, open the link in a request email, confirm, and check the report shows method "Email" and the version displayed.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** they tap **Acknowledge** in the email, **Then** a page shows their name, the due date and the policy text with a single confirm button, and no sign-in is needed.
2. **Given** that page, **When** it is only opened, for example by a mail security scanner, link preview or prefetch, **Then** nothing is recorded.
3. **Given** that page, **When** the person presses the confirm button, **Then** a confirmation with method "Email" is recorded and the page thanks them and keeps the policy text visible.
4. **Given** an email forwarded to a shared tablet, **When** someone opens it, **Then** the page states whose acknowledgement it records and tells anyone else not to confirm and to use their own email or ask to be recorded in person.
5. **Given** a link whose round has ended, or whose request is closed or withdrawn, or whose person left the audience or workspace or can no longer open the document, **When** it is opened, **Then** nothing can be recorded, no policy text is shown and a neutral message explains that the link is no longer active.
6. **Given** a request that requires a typed name, **When** the person confirms from the email page, **Then** they must type it there first.
7. **Given** an altered or guessed link, **When** it is opened, **Then** it reveals neither a person nor a document.

---

### User Story 3 - Trustworthy evidence for auditors (Priority: P1)

A compliance manager exports evidence for a policy and hands it to an auditor. The file shows who was asked, who confirmed, when, how and exactly which version of the text each person confirmed.

**Why this priority**: Evidence is why customers asked for this. A record that cannot be matched to the text, or can disappear, does not pass an audit.

**Independent Test**: Have one person confirm, edit the policy, have a second confirm, delete the first person and permanently delete the document. Then export as an admin and match each row to the right text.

**Acceptance Scenarios**:

1. **Given** two people who confirmed different versions, **When** an owner exports evidence, **Then** each row names the version confirmed and the archive has a readable copy of both versions.
2. **Given** a person who confirmed and was later suspended or deleted, **When** the report or export is viewed, **Then** they show as "Left the workspace" with their confirmation and their name and email as they were at the time.
3. **Given** a document with confirmations that was archived, deleted or permanently deleted, **When** an admin opens its request within the retention period, **Then** the report and the confirmed policy text can still be exported.
4. **Given** any user, including an admin, **When** they try to edit or delete a confirmation, **Then** no such action exists.
5. **Given** a withdrawn request with confirmations, **When** an admin looks for it, **Then** it is marked Withdrawn with who withdrew it and when, and its confirmations are intact.
6. **Given** a finished export, **When** someone other than its requester or an authorized admin opens the download link, **Then** they are refused.
7. **Given** a name or typed name that begins with a spreadsheet formula character, **When** the CSV is opened in a spreadsheet, **Then** it is shown as text and not evaluated.

---

### User Story 4 - Emails and reminders until people confirm (Priority: P2)

Everyone in the audience gets a first email. People who have not confirmed are reminded 3 days before the due date, on the due date and weekly after that. Owners can **Nudge** everyone outstanding.

**Why this priority**: Reminders replace manual chasing, but the feature already has value without them.

**Independent Test**: Start a request, move time through each reminder point and check who receives what as some people confirm.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** each reminder point is reached, **Then** they receive exactly one reminder for it.
2. **Given** a person who has confirmed, **When** the next reminder is due or an owner nudges, **Then** they receive nothing.
3. **Given** a person already reminded today for this request, **When** an owner nudges, **Then** they are skipped and the owner is told how many were sent and skipped.
4. **Given** a request 30 days past its due date, **When** that time passes, **Then** it closes and the banner, email links and reminders stop.
5. **Given** a workspace that has turned off content previews in emails, **When** a request or reminder is sent, **Then** it has no policy excerpt.

---

### User Story 5 - Record an in-person briefing (Priority: P2)

A charge nurse briefs the team at the morning huddle, opens the request, chooses **Record in person** and ticks the people who attended, or uploads the sign-in sheet.

**Why this priority**: Essential for clinical and store teams, but separate from the self-service flow.

**Independent Test**: As manager of one of two audience groups, record two members of your group, then try someone from the other group by picker and by sheet.

**Acceptance Scenarios**:

1. **Given** a manager of an audience group, **When** they choose **Record in person**, **Then** they can pick only audience members who currently belong to a group they manage.
2. **Given** picked people, **When** the manager saves, **Then** each is recorded as "In person — recorded by [manager]" with the briefing date, and is notified.
3. **Given** a request to Everyone, **When** a group manager records in person, **Then** they are still limited to members of groups they manage.
4. **Given** a sheet with valid, duplicate, unknown and out-of-group rows, **When** it is uploaded, **Then** valid people are recorded once and other rows are listed as skipped, without revealing whether an email belongs to a workspace user outside the manager's groups.
5. **Given** a manager who is in the audience, **When** they try to record themselves, **Then** they are told to confirm for themselves.
6. **Given** a briefing date in the future or before the current round started, **When** the manager saves, **Then** that entry is refused with the reason.

---

### User Story 6 - Handle policy changes and manage a request (Priority: P2)

Owners fix typos without disturbing anyone. After a material change they choose **Ask everyone again**. They can also change the audience and due date, close a request, or withdraw one sent by mistake.

**Why this priority**: Needed for a full policy cycle, after the first request works.

**Independent Test**: Collect confirmations, edit the document, ask again, and compare current and earlier rounds.

**Acceptance Scenarios**:

1. **Given** an open request with confirmations, **When** the document is edited, **Then** no status changes and nobody is emailed.
2. **Given** an open request, **When** an owner asks everyone again and sets a new due date, **Then** a new round starts, everyone still in the audience is outstanding and emailed, and earlier confirmations appear under "Earlier rounds".
3. **Given** a page opened before the new round, **When** the person confirms from it, **Then** nothing is recorded and they are asked to review the current text.
4. **Given** a request sent to Everyone by mistake, **When** an owner withdraws it, **Then** banners, To confirm entries, links and reminders stop, access it granted is removed, and it leaves the normal report history.
5. **Given** an owner removing people from the audience, **When** they save, **Then** outstanding people are removed and people who have confirmed in any round stay in the report.

---

### User Story 7 - Audience members can open what they are asked to read (Priority: P2)

A policy owner includes people who cannot yet open the document. They are given view access, provided the owner is allowed to share it.

**Why this priority**: It prevents dead ends, but must not become a way around sharing rules.

**Independent Test**: Start the same request as an editor who may share the document and as one who may not, with an audience member who has no access.

**Acceptance Scenarios**:

1. **Given** a requester who may manage the document's sharing, **When** they send to people without access, **Then** the dialog first says how many people, including guests, will gain access, and those people get view access that appears in the sharing panel.
2. **Given** a requester who can edit but not manage sharing, **When** they pick people without access, **Then** those people are listed as unable to be included, no access is granted, and the rest can still be asked.
3. **Given** a request that does not cover nested documents, **When** access is granted, **Then** the person gains no access to the nested documents.
4. **Given** a person who joins an audience group while the request is open, **When** they lack access, **Then** they get it only if the person who set the audience may still manage sharing; otherwise owners see them as "Needs access" and they are not emailed.
5. **Given** an outstanding person who leaves the only audience group they came from, **When** the change is processed, **Then** they leave the audience and lose access granted by the request.

---

### User Story 8 - Acknowledge a policy pack (Priority: P3)

An owner requests acknowledgement of the Employee Handbook and its 12 chapters as one request. People see how many documents they have confirmed and can move to the next.

**Why this priority**: Valuable for handbooks, and builds on the single-document flow.

**Independent Test**: Start a pack with three documents, confirm one in the app and the rest from the email, and check overall and per-document status.

**Acceptance Scenarios**:

1. **Given** a 13-document pack with 3 confirmed, **When** the person opens a covered document, **Then** the banner shows "3 of 13 documents confirmed" and links to the next one.
2. **Given** a pack, **When** a person has confirmed some documents, **Then** they are Outstanding overall, and Confirmed only once every covered document is confirmed.
3. **Given** the email page for a pack, **When** the person confirms, **Then** the page has shown every outstanding document and one press records a confirmation for each.
4. **Given** a nested document created or moved in during the round, **When** people view the pack, **Then** it is not covered until owners ask everyone again.

---

### User Story 9 - Workspace control (Priority: P3)

A workspace admin sees every request in the workspace and can turn the feature off.

**Why this priority**: Needed for governance and staged rollout, not for daily use.

**Independent Test**: Turn the feature off with an open request and check banners, emails, links and existing reports.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an admin turns the feature off, **Then** banners, To confirm entries, reminders, email links and new confirmations stop, all data is kept, and existing reports and exports stay available to those entitled to them.
2. **Given** the feature is turned back on, **When** a request is still open, **Then** it resumes without sending the reminders missed in between.
3. **Given** a request on a permanently deleted document, **When** an admin opens the workspace list of requests, **Then** it is listed and can be exported.

### Edge Cases

- **Document edited while someone is reading**: the confirmation refers to the version they were shown, not a newer one they never saw.
- **Unsaved history**: the latest saved history entry can lag behind the live text. Evidence must hold the text displayed, not the nearest older entry.
- **Document archived, unpublished or deleted while open**: the request pauses; no banner, reminder or email confirmation. It resumes if the document returns, and still closes on schedule.
- **Covered nested document becomes unavailable**: it stops counting toward completion; confirmations already given for it are kept.
- **Audience resolves to nobody, or more than 10,000 people**: refused before anything is created or sent. If later joiners would exceed the limit, they are not added and owners are told.
- **Person in the audience for several reasons**: they stay while any reason still applies.
- **Audience group deleted**: treated as every member leaving that group.
- **Suspended person reactivated while open**: they return to the audience as Confirmed or Outstanding.
- **Person joins after the due date**: they receive the first email and are shown as Overdue.
- **Due date less than 3 days away**: the missed pre-due reminder is skipped, not sent late.
- **Due date changed**: future reminders and automatic closing follow the new date; past reminders are not repeated.
- **Simultaneous confirmations by app, email or in person**: exactly one is kept, the first recorded.
- **Two owners start a request at the same time**: one succeeds and the other is told a request is already open.
- **A document has its own request and is in a pack**: both apply, each needs its own confirmation, and the banner shows the earliest due first.
- **Owner loses edit access**: they lose the report and management at once; other owners and admins keep them.
- **Sign-in sheet over 2,000 rows, unreadable or without an `email` column**: rejected as a whole with nothing recorded.
- **Public share page of a covered document**: never shows a banner, progress or confirm button.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: Policy owners and workspace admins MUST be able to start a request on a published, non-archived document they can open. Drafts and templates MUST be refused.
- **FR-002**: Guests and viewers MUST NOT start or manage requests or see reports, even if they can edit the document.
- **FR-003**: At most one open request MUST exist per document it was started on, including under simultaneous attempts. Closed requests MUST stay listed in the report history.
- **FR-004**: The request dialog MUST offer people, groups and Everyone (members, viewers and guests), a due date (default 14 days ahead, must be in the future), an optional plain-text message, a typed-name option and, where nested documents exist, a policy pack option. It MUST show a live count of distinct people.
- **FR-005**: A requester MUST only be able to select people and groups they are allowed to see in the workspace.
- **FR-006**: Owners and admins MUST be able to change the audience, due date and message of an open request, ask everyone again, nudge, close and withdraw it.
- **FR-007**: A request MUST close automatically 30 days after its due date. Closed requests MUST accept no confirmations and send no emails, but keep their report and export.
- **FR-008**: A request MUST pause while its document is archived, unpublished or deleted, and resume if the document becomes available before the closing date.

**Audience and access**

- **FR-009**: While a request is open, people who join an audience group, or join the workspace when the audience is Everyone, MUST be added and sent the first email, subject to FR-012.
- **FR-010**: People who no longer qualify MUST be removed if they have never confirmed, and kept if they have confirmed in any round. A person who qualifies in more than one way MUST remain while any still applies.
- **FR-011**: Audience members who cannot open a covered document MUST be given view-only access to it, visible in its sharing panel. This MUST NOT reduce access they already have, or give access to documents the request does not cover.
- **FR-012**: Access MUST only be granted on the authority of a person who may manage sharing for that document at that moment. This applies to each covered document, and to people added later on the authority of whoever last set the audience. People who cannot be granted access MUST NOT be asked and MUST be shown to owners as "Needs access".
- **FR-013**: Before sending or saving audience changes, the dialog MUST show how many people, and how many of them guests, will gain access.
- **FR-014**: Access granted by a request MUST be removed when it is withdrawn or the person leaves its audience, unless they hold access for another reason. Closing MUST NOT remove access.

**Confirming**

- **FR-015**: Outstanding audience members MUST see the banner on every covered document and the request in their To confirm list. The banner MUST name the account that will be recorded.
- **FR-016**: People MUST only be able to confirm for themselves, while in the audience of an open request and able to open the document.
- **FR-017**: Each confirmation MUST record the person, request, round, covered document, policy version, time, method, and IP address and browser. It MUST record the typed name where required, and keep the person's name and email as they were at the time.
- **FR-018**: The policy version recorded MUST be the one displayed to the person. The system MUST accept only a version that was current at some point in the current round; otherwise it MUST ask the person to review the current text.
- **FR-019**: Each person MUST have at most one confirmation per covered document per round. Repeats, including simultaneous ones, MUST return the existing confirmation unchanged.

**Confirming from email**

- **FR-020**: Request and reminder emails MUST contain the message, due date, **Open policy** and **Acknowledge**, plus an excerpt of up to 600 characters unless the workspace has turned off content previews in emails.
- **FR-021**: **Acknowledge** MUST open a page that needs no sign-in, names the person it is for, shows the current text of each outstanding covered document read-only, and offers one confirm button. Opening the page MUST NOT record anything; only a deliberate press may.
- **FR-022**: The page MUST state that only the named person may confirm and tell anyone else what to do instead.
- **FR-023**: Each link MUST be unguessable, usable only for one person, one request and one round, and usable for nothing else. It MUST NOT sign the person in or expose comments, history, other people or other documents.
- **FR-024**: A link MUST work from the first email until the round ends. It MUST stop working when the request is closed, withdrawn or paused, a new round starts, the feature is off, or the person leaves the audience or workspace or loses access to the document. An inactive link MUST show no policy text and no personal details.
- **FR-025**: After confirming, the page MUST show the confirmation and the policy text for as long as the link is active.
- **FR-026**: Email pages MUST be excluded from search indexing, MUST NOT pass the link to other sites, and MUST limit repeated attempts. Links MUST NOT appear in reports, exports, logs or activity history.
- **FR-027**: Where public sharing is turned off for the workspace or collection, the page MUST require sign-in before showing policy text or accepting a confirmation. The request dialog MUST tell the owner so.

**In-person briefings**

- **FR-028**: Recording in person MUST be limited to group managers, and to people who are in the audience and currently members of a group they manage that is part of the audience. For Everyone, every group counts as part of the audience, but the limit to members of the manager's own groups still applies.
- **FR-029**: Group managers MUST be able to open the document, MUST NOT record themselves, and MUST NOT see who has or has not confirmed. The result MUST NOT identify people who had already confirmed.
- **FR-030**: Managers MUST be able to upload a CSV sheet with `email` and optional `date` columns and up to 2,000 rows, under the same rules as the picker. Rows that cannot be recorded MUST be listed and skipped, with one shared reason for emails that are unknown, outside the audience or outside the manager's groups.
- **FR-031**: In-person confirmations MUST store the recorder and the briefing date, which defaults to today and MUST fall between the start of the round and today. They hold the version current when recorded. The IP address and browser MUST be labeled as the recorder's.
- **FR-032**: Each person recorded in person MUST be notified who recorded it and for which policy.
- **FR-033**: Uploaded sheets MUST be readable only by the uploader while being processed, and MUST be deleted afterwards.

**Changes and rounds**

- **FR-034**: Edits to a covered document MUST NOT change a confirmation, change a status, start a round or send email.
- **FR-035**: **Ask everyone again** MUST require a due date (default 14 days ahead), start a new round, make the whole audience outstanding, send the first email and keep earlier rounds in the report.
- **FR-036**: The documents covered by a pack MUST be fixed at the start of each round: the published nested documents, at any depth, that the person starting the round can open. The dialog MUST show how many are covered and left out.

**Emails and notifications**

- **FR-037**: Reminders MUST go only to outstanding people, 3 days before the due date, on the due date and weekly afterwards until the request closes. A person's confirmation status MUST be rechecked at the time of sending.
- **FR-038**: A person MUST receive at most one reminder per request per day, nudges included, and never the same reminder twice.
- **FR-039**: Request and reminder emails MUST be sent regardless of the person's notification settings. In-app and chat notifications MUST respect them. Suspended or deleted people MUST receive nothing.

**Privacy and reporting**

- **FR-040**: Individual statuses and confirmation details MUST be available only to policy owners of the request's document and to workspace admins. This MUST hold for every channel: screens, live updates, activity history, API, webhooks, notifications and assistant tools.
- **FR-041**: Other people who can read the document MUST receive only the request's basic details, overall progress and their own status. Live progress updates MUST carry no information about who confirmed.
- **FR-042**: The Report tab MUST list each audience member with status (Confirmed, Outstanding, Overdue, Needs access, Left the workspace), time, method, recorder, typed name, version confirmed, IP address and browser. It MUST offer filters for status, group and method, with earlier rounds collapsed.
- **FR-043**: Progress MUST count people, not documents, update live, and exclude people who have left the workspace from both numbers. For packs, a person counts once every covered document is confirmed, and the report MUST also show status per document.
- **FR-044**: Workspace admins MUST have a list of all requests, including closed and withdrawn ones and those on archived or deleted documents. Admin access to a report MUST NOT give access to the current text of a document they cannot otherwise open.
- **FR-045**: Policy owners MUST keep the report and export while a document is archived. After deletion, only admins have them.

**Evidence and retention**

- **FR-046**: **Export evidence** MUST run in the background for a chosen round (default current) and email a download link to the person who started it. Downloading MUST require sign-in and a fresh permission check.
- **FR-047**: The export MUST be a ZIP containing:
  - `acknowledgements.csv`, with one row per audience member and covered document: name, email, status, acknowledged at, method, recorded by, briefing date, typed name, document and policy version. The document title, last-updated date, round and export time are in the header.
  - A readable copy of every policy version confirmed in that round, named so each row can be matched to its text. Copies are PDF, or self-contained HTML in editions without PDF export. If nobody has confirmed, it contains the current version.
- **FR-048**: The export MUST omit IP addresses and browsers, neutralize spreadsheet formulas, and respect the workspace setting for who may see email addresses. It MUST include policy text only for documents the exporter can open, except that admins may export confirmed versions of deleted documents.
- **FR-049**: Confirmations MUST NOT be editable or deletable by anyone, including admins, through any product surface.
- **FR-050**: Requests, audience, confirmations and the policy versions confirmed MUST be kept for at least seven years after the request closes or is withdrawn. They MUST survive archiving, deletion and permanent deletion of the document, deletion of its history, and suspension or deletion of any person involved. They are then removed automatically.
- **FR-051**: Withdrawing MUST remove the request from audience members and the normal report history, and MUST keep its confirmations as a record marked Withdrawn, with who and when, visible to owners and admins on demand.
- **FR-052**: Suspended and deleted people MUST show as "Left the workspace", receive no emails, not count as outstanding, and keep their confirmations.

**Workspace control, integrations and logging**

- **FR-053**: The feature MUST be available on Business and Enterprise plans and in every self-hosted edition, with a staged-rollout control and a workspace setting that is on by default and changeable only by admins.
- **FR-054**: Turning the feature off, or losing the plan, MUST stop banners, reminders, links, new requests and new confirmations, and MUST keep all data and existing reports and exports.
- **FR-055**: Starting, updating, confirming, recording in person, asking again, nudging, closing, withdrawing and exporting MUST be written to the workspace audit log with the actor. Entries identifying who confirmed MUST be visible only to workspace admins.
- **FR-056**: Requests MUST be available through the public API, and listing, viewing and confirming through assistant (MCP) tools, under the same rules as the app. Confirmations made that way MUST be distinguishable in the report and export.
- **FR-057**: The system MUST support 10,000 audience members per request and refuse larger audiences.
- **FR-058**: The system MUST make it possible to measure requests started per active workspace, median time to 90% confirmed, share of confirmations by method, reminders per confirmation and exports per closed request.

### Key Entities

- **Acknowledgement request**: an ask to confirm a policy. Holds the document, whether it is a pack, who started it, who last set the audience, the audience selection, message, typed-name option, due date, current round and state (open, paused, closed or withdrawn).
- **Round**: one cycle within a request, with its start time, due date and fixed set of covered documents.
- **Audience member**: a person asked by a request, every reason they are included (individually, through which groups, Everyone), when they were added, and any access the request granted them.
- **Confirmation**: a permanent record that one person acknowledged one covered document in one round, with the details in FR-017 and, for in-person confirmations, the recorder and briefing date.
- **Policy version**: the preserved title and content that one or more confirmations refer to, kept independently of the document's lifetime.
- **Evidence export**: a background-generated file for one round, tied to the person who started it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of first-time policy owners start a request in under 2 minutes without help from an admin.
- **SC-002**: 90% of people who confirm from an email on a phone record it within 1 minute of opening the page, excluding reading time, without signing in.
- **SC-003**: 100% of exported confirmations can be matched to the exact text confirmed, including after later edits or permanent deletion of the document.
- **SC-004**: No confirmations are recorded by automated opening of links in emails.
- **SC-005**: In access tests of every channel, readers who are not owners or admins obtain no other person's status or details.
- **SC-006**: No one gains access to a document through a request that the responsible requester could not have granted by sharing it.
- **SC-007**: No reminders are sent to people who had already confirmed when the reminder went out, and no one gets more than one per request per day.
- **SC-008**: Progress shown to people with the document open is updated within 5 seconds of a confirmation.
- **SC-009**: A request to 10,000 people is accepted within 10 seconds, and all first emails are handed off for delivery within 1 hour.
- **SC-010**: An evidence export for 10,000 people is ready within 15 minutes.
- **SC-011**: At least 40% of confirmations in frontline workspaces come from email.
- **SC-012**: Before general availability, 3 of 4 design partners run their annual policy cycle in Outline, Tallis Payments' auditor accepts the export without rework, and no P1 bugs are open.

## Assumptions

### Decisions that depart from the PRD

These need product confirmation, as each changes something the PRD states.

| # | PRD | Decision | Reason |
|---|-----|----------|--------|
| 1 | Opening the email link records the acknowledgement (§5.3, §10) | The link opens a page and the person presses once to confirm (FR-021) | Mail scanners and previews open links automatically, which would create false evidence (G1). It is still one tap after the email, without sign-in (G2). |
| 2 | Links stay valid while the request is open (§10) | Links are valid for one round (FR-024) | An old email must not confirm a policy that has since changed. The new round sends a new email. |
| 3 | Reminders may be forwarded to a shared tablet "for whoever is on shift" (§10) | A forwarded link works, but only for the named person, and says so (FR-022) | Anyone else confirming would falsify the record. Others use their own email or an in-person briefing. Without sign-in, misuse by someone holding the email can be discouraged but not prevented. |
| 4 | Withdrawing deletes responses (§5.7, §7) | The request disappears for the audience, but the record is kept, marked Withdrawn (FR-051) | G1 says nobody deletes an acknowledgement once given. Otherwise any editor could erase evidence. |
| 5 | Anyone who can read the document gets `responses` from the API and live updates (§7, §9, §11) | They get only progress and their own status (FR-040, FR-041) | G4. Hiding the Report tab does not protect data already sent. |
| 6 | The export contains the document as it reads at export time (§5.6, §7) | It contains each version actually confirmed (FR-047) | G1 and the auditor's "who, which version, when". Policies are edited while requests are open. |
| 7 | A response refers to the latest saved revision (FR-7, §7) | It refers to the version displayed (FR-018) | Saved history lags behind the live text, and people can have an older page open. |
| 8 | Everyone lacking access is given it (FR-4, §7) | Only where the requester may manage sharing (FR-012) | Editing a document does not include the right to share it today, so this would bypass sharing rules. |
| 9 | For Everyone, any group manager can record (§11) | Managers may record only members of groups they manage (FR-028) | Otherwise the manager of any small group could confirm for the whole workspace. |
| 10 | Guests and viewers "can't edit documents" (§11) | They are excluded explicitly (FR-002) | They can be given edit access to individual documents today. |
| 11 | The policy copy is always a PDF (§5.6, §7), in every self-hosted edition (§12) | HTML where PDF export is unavailable (FR-047) | The community edition does not offer PDF export today, so both statements cannot hold. |
| 12 | One response per person per round (§7), or per document (§8) | One per covered document per round (FR-019) | Policy packs need it, and the leaning in §14 agrees. |

### Other assumptions

- **Seven-year retention** needs dedicated preservation. Today a deleted document and its history are permanently removed after about 30 days, a deleted user's name and email are erased, and activity events are removed after a year. Name and email are kept in evidence under the customer's compliance obligation. Legal should confirm how this fits personal-data erasure requests.
- **Workspace deletion** ends retention: evidence is removed with the workspace, and customers are expected to export first.
- **"Owners"** are everyone who can edit the document, as in the PRD. In collections where all members can edit, all members can see the report; the request dialog should make this clear.
- **Workspace admins** are not treated as managers of every group for in-person recording. They must hold the Manager role, so the recorder is someone responsible for the team.
- **Group managers can add people to their own groups.** The named recorder, the notification to the person and the audit log are the safeguards.
- **Everyone** includes invited people who have not signed in yet, because frontline staff may only ever use the email. New joiners are added while the request is open.
- **Sign-in where public sharing is off (FR-027)** respects an existing admin control at the cost of G2 in those workspaces. Admins who want sign-in-free confirmation must allow sharing.
- **Email visibility**: if the workspace hides email addresses from an owner, their report and export omit them; an admin's export includes them.
- **In-person and typed names**: a typed name is not collected in person; the recorder's identity takes its place.
- **Due dates** end at the end of the day in the time zone of the person who set them.
- **Open questions in PRD §14**: packs show both overall and per-document status. Localizing excerpts, quizzes, asking only some people again and Microsoft Teams reminders are out of scope for 1.15.
- **Out of scope**: legally binding e-signatures, approval workflows, direct GRC integrations, acknowledgements on drafts, templates or public share pages, and Slack features beyond the existing chat notifications.
- **Dependencies**: existing sharing, groups, notifications, email delivery, live updates, background exports, audit log and plan entitlements.
- **No migration** of acknowledgements from other tools is included.
