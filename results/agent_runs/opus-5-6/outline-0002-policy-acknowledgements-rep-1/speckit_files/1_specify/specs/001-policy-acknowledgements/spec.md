# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements (Draft v0.7, 7 December 2026, target release 1.15). Let the people who own a policy ask a set of people to read it and confirm that they have, and give them, and their auditors, a trustworthy record of who confirmed, when and how."

> Where the PRD contradicts itself, or conflicts with how Outline works today, this specification chooses one behaviour. Every such choice is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd) (D1–D12) and should be reviewed by Product.

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Policy owner**: anyone who can edit the document a request was started on. Workspace admins have the same rights over requests.
- **Audience member**: a member, viewer or guest who has been asked to confirm.
- **Group manager**: a user with the *Manager* role in a group.
- **Covered document**: the document the request was started on and, for a policy pack, the nested documents included in it.
- **Round**: one cycle of asking the audience. A request starts in round 1.

### User Story 1 - Ask people to confirm a policy, and confirm it in Outline (Priority: P1)

A policy owner opens a published policy, chooses **Request acknowledgement**, picks people, groups or Everyone, sets a due date and sends. Each audience member sees a banner on the document and an entry in their **To confirm** list, reads the policy and presses **I've read and understood**. The owner sees who has and has not confirmed.

**Why this priority**: This is the smallest version that replaces a spreadsheet or form: a request, a confirmation and a record tied to the text that was confirmed.

**Independent Test**: As a non-admin editor, start a request for three people. Confirm as one of them, then check the owner's report, the other members' view and the stored version of the policy.

**Acceptance Scenarios**:

1. **Given** a published document the user can edit, **When** they open the request dialog, **Then** they can choose people, groups or Everyone, see a live count of distinct people, and see a due date defaulting to 14 days ahead.
2. **Given** a completed dialog, **When** the owner sends it, **Then** every audience member who can open the document sees the banner and a **To confirm** entry, without any workspace admin being involved.
3. **Given** an audience member viewing the document, **When** they press **I've read and understood**, **Then** the banner changes to "You confirmed on [date]", the entry leaves **To confirm**, and the response records the person, time, method, device details and the exact version of the text.
4. **Given** a request that requires a typed name, **When** the member confirms without typing one, **Then** nothing is recorded and they are asked for it.
5. **Given** a member who has already confirmed in this round, **When** they confirm again, including from two devices at once, **Then** the original response is returned unchanged and no second one exists.
6. **Given** a reader who is neither an owner nor an admin, **When** they view the document or request the same data by any other route, **Then** they receive only the overall progress and their own status, never another person's status or details.
7. **Given** a draft, template or archived document, or one that already has an open request, **When** a user tries to start a request, **Then** it is refused with the reason.

---

### User Story 2 - Confirm from the email without signing in (Priority: P1)

A store employee receives the email on their phone and taps **Acknowledge**. A page opens showing their name, the policy text and one **I've read and understood** button. They tap it and see that their acknowledgement was recorded. They never sign in.

**Why this priority**: Frontline staff are the largest audience and will not complete anything that needs a password. The evidence is only useful if a confirmation reflects a person's action.

**Independent Test**: Open the link in a signed-out phone browser, confirm, and check the record. Separately, fetch the link the way a mail scanner does and check that nothing is recorded.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member, **When** the request starts, **Then** they receive an email with the owner's message, due date, a policy excerpt of up to 600 characters, **Open policy** and **Acknowledge**.
2. **Given** a signed-out person who taps **Acknowledge**, **When** the page opens, **Then** it shows whose acknowledgement it is, the policy text and a confirm button, and nothing has been recorded yet.
3. **Given** that page, **When** they press the button, **Then** a response with method "From email" is recorded and the page shows "Thanks, Ana — your acknowledgement was recorded" with the policy still readable.
4. **Given** a mail scanner, link preview or browser prefetch that opens the link, **When** no one presses the button, **Then** no response is recorded.
5. **Given** a person who already confirmed in this round, **When** they open any link from this request, **Then** they see their existing confirmation and the policy.
6. **Given** a request that is closed or withdrawn, or a recipient who is suspended, deleted, removed from the audience or no longer able to open the policy, **When** the link is opened, **Then** nothing is recorded and no policy text is shown.
7. **Given** a forwarded email opened by someone else, **When** the page opens, **Then** it states clearly that it confirms for the named recipient only and tells anyone else not to confirm.
8. **Given** a response recorded from the email, **When** it is saved, **Then** the named person receives a receipt telling them what was recorded and whom to contact if it was not them.

---

### User Story 3 - Follow progress and chase what is outstanding (Priority: P2)

A policy owner opens the **Report** tab, filters to people who are outstanding, and nudges them. Automatic reminders do the rest and stop for each person as soon as they confirm.

**Why this priority**: Chasing people is the main manual cost today, but a request can deliver value before it is automated.

**Independent Test**: Start a request, advance time through the reminder schedule, confirm as some members, and compare emails sent with the report.

**Acceptance Scenarios**:

1. **Given** an owner or workspace admin, **When** they open the Report tab, **Then** they see one row per audience member with status, date, method, recorder, typed name, version and device details, filterable by status, group and method.
2. **Given** a user who cannot edit the document and is not an admin, **When** they try to reach the report by any route, **Then** access is refused.
3. **Given** an outstanding member, **When** it is 3 days before the due date, the due date, or each week after, **Then** they get one reminder.
4. **Given** a member who confirms after a reminder was prepared but before it is sent, **When** sending is attempted, **Then** it is not sent.
5. **Given** an owner who presses **Nudge**, **When** some outstanding people were already emailed about this request in the past 24 hours, **Then** those people are skipped and the owner sees how many were sent and skipped.
6. **Given** several people viewing the document, **When** someone confirms, **Then** everyone's progress count updates without a reload, and only owners and admins receive the individual's details.

---

### User Story 4 - Export evidence for an auditor (Priority: P2)

A compliance manager exports a ZIP containing a list of who confirmed, when, how and which version, together with the text of every version that was confirmed.

**Why this priority**: Evidence is the reason many customers want the feature, but it is needed after responses have been collected.

**Independent Test**: Collect confirmations either side of an edit, export, and match each row to the included text of the version that person confirmed. Repeat after permanently deleting the document and a respondent.

**Acceptance Scenarios**:

1. **Given** a request with responses, **When** an owner exports evidence, **Then** it is prepared in the background and they are emailed a link when it is ready.
2. **Given** people who confirmed different versions, **When** the export is opened, **Then** each confirmed row identifies its version and the text of each of those versions is included, alongside the current text.
3. **Given** a respondent who has since been suspended or deleted, **When** evidence is exported, **Then** their response still shows the name and email they had when they were asked, with status *Left the workspace*.
4. **Given** a policy that has been archived or permanently deleted, **When** a workspace admin looks for its evidence within seven years, **Then** the report, responses and confirmed text can still be viewed and exported.
5. **Given** a name or message beginning with characters a spreadsheet would treat as a formula, **When** the CSV is opened, **Then** it is shown as plain text.
6. **Given** someone who no longer has rights over the request, **When** they follow an export link, **Then** the download is refused.

---

### User Story 5 - Record in-person briefings (Priority: P2)

After the morning huddle, a charge nurse chooses **Record in person**, ticks the members of their group who attended, or uploads the sign-in sheet, and saves.

**Why this priority**: Clinical and shift-based teams need it, and it builds on the core request and record.

**Independent Test**: As a manager of one of two audience groups, record attendance by picker and by CSV and check that only members of that group can be recorded.

**Acceptance Scenarios**:

1. **Given** a manager of a group in the audience, **When** they open **Record in person**, **Then** they see only audience members in groups they manage, with whether each has confirmed and nothing about their devices.
2. **Given** selected people, **When** the manager saves, **Then** each gets a response "In person — recorded by [manager]" with the briefing date, and each is sent a receipt.
3. **Given** a request sent to Everyone, **When** a group manager records attendance, **Then** they can record only for members of the groups they manage.
4. **Given** a manager who is also in the audience, **When** they try to record themselves in person, **Then** it is refused and they are directed to confirm normally.
5. **Given** a sheet of up to 2,000 rows, **When** it is uploaded, **Then** valid rows are recorded and all others are skipped and listed with row numbers and a reason that does not reveal whether an unlisted address belongs to a workspace user.
6. **Given** someone who already confirmed this round, **When** they are recorded in person, **Then** the existing response is unchanged and they are reported as already confirmed.
7. **Given** a briefing date in the future or before the current round started, **When** it is submitted, **Then** that entry is rejected.

---

### User Story 6 - Handle policy changes and new rounds (Priority: P3)

A typo fix disturbs no one. When the policy materially changes, the owner chooses **Ask everyone again**, sets a new due date and starts a new round while earlier responses remain on record.

**Why this priority**: It matters over the life of a policy, not for the first request.

**Independent Test**: Edit the document during a request and verify that nothing resets; then start a second round and verify statuses, emails and history.

**Acceptance Scenarios**:

1. **Given** an open request with confirmations, **When** a covered document is edited, **Then** no status changes, no email is sent, and each response still points to the version that person confirmed.
2. **Given** an open request, **When** an owner asks everyone again, **Then** the round number increases, all current audience members become outstanding and receive the first email, and earlier responses appear under "Earlier rounds".
3. **Given** two owners who ask again at the same moment, **When** both actions are processed, **Then** only one new round starts.

---

### User Story 7 - Keep the audience and access right (Priority: P3)

The audience follows group membership while a request is open. People who cannot open the policy are given view access when the owner is allowed to share it, and are flagged to the owner otherwise.

**Why this priority**: Essential for long-running requests and restricted documents, but the main flow works for people who already have access.

**Independent Test**: Start requests as an owner with and without sharing rights, add and remove group members, and check audience, access and email in each case.

**Acceptance Scenarios**:

1. **Given** an owner allowed to share the document, **When** they send a request to people who cannot open it, **Then** the dialog states how many will gain access before sending, and those people receive view access to the covered documents only.
2. **Given** an owner who can edit but not share the document, **When** the audience includes people who cannot open it, **Then** no access is granted, those people are marked **Needs access**, the owner is told who they are, and everyone else is asked as normal.
3. **Given** a person marked **Needs access**, **When** someone with sharing rights gives them access, **Then** they receive the first email and become outstanding without the owner acting.
4. **Given** an open request whose audience includes a group, **When** someone joins the group, **Then** they join the audience, get access on the same terms as above, and receive the first email.
5. **Given** a person who leaves the group, **When** they have a response in any round or are in the audience another way, **Then** they stay; otherwise they are removed along with any access this request gave them.
6. **Given** someone who already has greater access, **When** they are added to a request, **Then** their access is never reduced.

---

### User Story 8 - Policy packs (Priority: P3)

An owner requests acknowledgement of a handbook and its chapters together. Members work through them with a "3 of 13 documents confirmed" banner that links to the next.

**Why this priority**: Valuable for handbooks, but each chapter can be requested separately until it exists.

**Independent Test**: Start a pack on a document with nested documents, including one the owner cannot edit, and confirm each in turn.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner includes them, **Then** the dialog lists what is covered and names, only where the owner may see them, those left out because the owner cannot edit them.
2. **Given** a pack, **When** a member confirms one document, **Then** the banner shows documents confirmed out of the total and links to the next unconfirmed one.
3. **Given** a member who has confirmed some but not all documents, **When** the owner views the report, **Then** the member is *Outstanding* overall with per-document progress, and becomes *Confirmed* only after the last one.
4. **Given** a pack email link, **When** it is opened, **Then** the person can read and confirm each covered document on its own from that link without signing in.

---

### User Story 9 - Close, withdraw and administer (Priority: P3)

Owners close finished requests and withdraw mistaken ones. Admins turn the feature on or off for the workspace.

**Why this priority**: Housekeeping that keeps the feature tidy and safe.

**Independent Test**: Close one request, withdraw another that already has a response, turn the feature off, and verify banners, emails, links and retained records.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner closes it or 30 days pass after its due date, **Then** banners, reminders and email links stop, and its report and export remain available.
2. **Given** a request started by mistake, **When** an owner withdraws it, **Then** it disappears at once from banners, **To confirm** lists, progress and the normal report history, pending emails are cancelled, and access it granted is removed.
3. **Given** a withdrawn request that had responses, **When** an owner or admin opens **Withdrawn requests**, **Then** the responses are intact, with who withdrew it and when.
4. **Given** an admin turns the feature off, **When** members use Outline, **Then** no banners, lists, reminders or confirmations are available, while existing reports and exports remain available to owners and admins.

### Edge Cases

- **Edit while reading**: the response records the text as it stood when the person was shown it, including edits too recent to appear in the document's history. If the text on screen or on the email page is out of date when they confirm, the version recorded is still the one they were shown.
- **Document archived, unpublished or deleted while open**: banners, emails, links and confirmation pause. They resume if it is restored before the automatic closing date. In a pack, an unavailable nested document stops counting toward completion while the rest continue.
- **Nested documents added, moved or edited during a round**: covered documents are fixed when the round starts. **Ask everyone again** refreshes the set.
- **Overlapping requests**: a document covered by a pack and by its own request shows both; confirming one does not confirm the other.
- **Overlapping audience sources**: someone chosen individually and through two groups is counted, emailed and listed once, and leaving one group does not remove them.
- **Empty or oversized audience**: a request with no eligible people, or more than 10,000, is refused before anything is created or sent.
- **Short due date**: if the 3-day reminder date has passed when the request starts, it is skipped rather than sent immediately.
- **Outage or feature turned back on**: missed reminders are not sent in a burst; each person gets at most one.
- **Owner leaves or loses edit access**: the request continues and is managed by anyone who can still edit, or by an admin.
- **Suspended user reactivated while the request is open**: they return to the outstanding list and reminders resume.
- **All group managers absent**: people can still confirm in Outline or from email.
- **Malformed sheet**: a missing `email` column, unreadable file or more than 2,000 rows rejects the whole file with an explanation. Duplicate emails count once.
- **Confirming at closing time**: a confirmation accepted before closing counts; one after is refused with a clear message.
- **Shared store tablet**: the email page works whether nobody, the recipient or another user is signed in, and always confirms for the person named on the page.
- **Email cannot be delivered or no email is on file**: the person remains outstanding and can confirm in Outline or in person.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: Policy owners MUST be able to start a request on any published, non-archived document they can edit, without involving an admin. Drafts and templates MUST be refused.
- **FR-002**: A document MUST have at most one open request started on it at a time, including when two people start one simultaneously. Closed requests MUST remain listed in its report history.
- **FR-003**: The audience MUST be any mix of individual users, groups and Everyone (all active members, viewers and guests), with a live count of distinct people before sending and a limit of 10,000.
- **FR-004**: Owners MUST be able to set a due date (default 14 days, must be in the future), an optional plain-text message of up to 1,000 characters, whether a typed name is required, and whether nested documents are covered.
- **FR-005**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, nudge, close, withdraw and export. The right to do so MUST be checked at the time of each action.
- **FR-006**: Changing the audience MUST ask only newly added people. Removing someone MUST NOT remove any response they have given.
- **FR-007**: Requests MUST close automatically 30 days after the due date. Closed requests cannot be reopened or receive further responses.
- **FR-008**: Withdrawing MUST immediately stop all banners, lists, emails and links for the request and hide it from everyone but owners and admins. Responses already given MUST be retained and marked withdrawn. A request with no responses MAY be removed entirely.

**Audience and access**

- **FR-009**: While a request is open, people who join an audience group MUST be added and asked; with Everyone, people who join the workspace MUST be added and asked.
- **FR-010**: People who leave an audience group MUST be removed from the audience unless they have a response in any round or are included another way.
- **FR-011**: Audience members who cannot open a covered document MUST be given view-only access when the person who chose that audience is allowed to share that document, following all existing sharing restrictions of the document, collection and workspace. The request MUST NOT let anyone share what they could not otherwise share.
- **FR-012**: Where access cannot be given, the person MUST be marked **Needs access** to owners, MUST NOT be emailed or shown policy content, and MUST be asked automatically once they gain access.
- **FR-013**: Rules FR-011 and FR-012 MUST apply equally to people added later, using the sharing rights held at that moment by the person who chose the audience.
- **FR-014**: Access given by a request MUST be limited to covered documents, MUST NOT extend to nested documents that are not covered, MUST never lower existing access, and MUST be visible in the document's sharing panel.
- **FR-015**: Access given by a request MUST be removed when the person is removed from the audience or the request is withdrawn, unless they also hold it another way. It MUST remain after normal closing. Access later removed by hand MUST NOT be given again automatically.
- **FR-016**: A policy pack MUST cover only published, non-archived nested documents that the requester can edit, fixed at the start of each round.

**Confirming**

- **FR-017**: Outstanding audience members MUST see the banner on every covered document and the request in their **To confirm** list until they confirm.
- **FR-018**: A signed-in audience member MUST be able to confirm only for themselves, and only for a covered document they can open in an open request.
- **FR-019**: Every response MUST record the person, covered document, round, method, time, typed name if required, the exact version of the text, and the IP address and browser used. Method MUST be one of: in Outline, from email, in person.
- **FR-020**: The version recorded MUST be the text shown to the person when they confirmed, not merely the latest entry in the document's history.
- **FR-021**: There MUST be at most one response per person, covered document and round, under any concurrency or combination of methods. Later attempts MUST return the first response unchanged.
- **FR-022**: No user, including owners and admins, MUST be able to edit or delete a response through any part of the product.
- **FR-023**: When a typed name is required, it MUST be required both in Outline and on the email page. In-person responses do not require it.

**Email confirmation**

- **FR-024**: The **Acknowledge** link MUST work without signing in and open a page showing the recipient's name, the current policy text and a confirm button. Opening the link MUST NOT record anything; only pressing the button does.
- **FR-025**: Links MUST be impractical to guess or derive from identifiers visible in the product, and MUST be usable only for the one recipient and request they were issued for.
- **FR-026**: Links MUST remain valid across rounds while the request is open and MUST stop working, without showing policy text, when the request closes or is withdrawn, the feature is off, or the recipient is no longer an active audience member able to open the policy.
- **FR-027**: The page MUST give access only to the covered documents and the recipient's own status. It MUST NOT sign the person in, reveal other people or workspace content, be indexed by search engines, or pass the link on to other sites.
- **FR-028**: The page MUST state that it confirms for the named recipient only. The report MUST label these responses as given from email without sign-in.
- **FR-029**: A receipt MUST be sent to the named person for every response recorded from email or in person, stating the policy, time, method and recorder, and whom to contact if it is wrong.
- **FR-030**: Repeated or automated attempts to open or confirm links MUST be limited without blocking many staff confirming from one shared location.

**In-person briefings**

- **FR-031**: Group managers MUST be able to record in-person responses only for people who are both in the request's audience and in a group they manage that is part of that audience. With Everyone, every group counts as part of the audience, but the manager is still limited to members of their own groups.
- **FR-032**: Group managers MUST NOT record in-person responses for themselves and MUST be able to open the covered document.
- **FR-033**: Managers MUST be able to use a picker or upload a CSV of up to 2,000 rows with `email` and optional `date` columns. Only the uploader's own file may be used, and it MUST NOT be kept once processed.
- **FR-034**: Each in-person response MUST store who recorded it, when, and the briefing date, which defaults to today and MUST be between the start of the current round and today. The device details MUST be labelled as the recorder's.
- **FR-035**: Rows that cannot be recorded MUST be skipped and reported by row. Unknown emails and people outside the manager's scope MUST be reported with the same reason.
- **FR-036**: An in-person response MUST reference the version of the text current on the briefing date. For a pack it MUST cover every covered document.

**Rounds and changes**

- **FR-037**: Edits to a covered document MUST NOT change responses, start a round or send email.
- **FR-038**: **Ask everyone again** MUST ask for a new due date, start exactly one new round, keep earlier responses, make the current audience outstanding and send the first email again.

**Emails and notifications**

- **FR-039**: The first email and reminders MUST include the message, due date, excerpt of up to 600 characters, **Open policy** and **Acknowledge**, with a subject naming the policy and due date. The excerpt MUST be left out when the workspace has turned off content previews in emails.
- **FR-040**: Reminders MUST be sent 3 days before the due date, on it, and weekly after until the person confirms or the request closes.
- **FR-041**: No person may receive more than one request, reminder or nudge email per request in 24 hours. The first email of a new round is the only exception.
- **FR-042**: Immediately before each email is sent, the system MUST recheck that the person is active, still outstanding and able to open the policy, and that the request is open and the feature on.
- **FR-043**: These emails MUST be sent to outstanding people regardless of their notification preferences. In-app and chat notifications MUST respect those preferences.
- **FR-044**: A failure to send an email MUST NOT undo or block the request or response it relates to.

**Reporting and privacy**

- **FR-045**: Owners and admins MUST have a Report tab listing every audience member with status, response time, method, recorder, briefing date, typed name, version, IP address and browser, for the current round and, collapsed, earlier rounds, with filters for status, group and method. The list MUST remain usable at 10,000 people.
- **FR-046**: Statuses MUST be *Confirmed*, *Outstanding*, *Overdue*, *Needs access* and *Left the workspace*. For packs, *Confirmed* requires every covered document, with per-document progress shown.
- **FR-047**: Individual responses, statuses and audience lists MUST be available only to owners and admins, except that group managers may see name and confirmation status for the people they can record. This MUST be enforced for every route by which data leaves the product, including live updates, programmatic access, connected tools, search and activity feeds, not only by hiding the tab.
- **FR-048**: Anyone else who can open the document MUST receive only the overall counts and, if in the audience, their own status and response.
- **FR-049**: Progress MUST be the number confirmed out of those confirmed plus those still being asked, shown on the banner and report and updated live.
- **FR-050**: Suspended and deleted users MUST show as *Left the workspace*, leave the outstanding count, receive no email, and keep their responses.

**Evidence and retention**

- **FR-051**: Owners and admins MUST be able to export evidence for any round of an open, closed or withdrawn request, defaulting to the latest, as a background task with an emailed download link.
- **FR-052**: The export MUST be a ZIP with `acknowledgements.csv` and the text of the current document plus each distinct version confirmed in that round, as readable, self-contained files. Files MUST be PDF where the installation can produce it and otherwise a printable web page.
- **FR-053**: The CSV MUST have one row per audience member (per covered document for packs) with name, email, status, acknowledged at, method, recorded by, briefing date, typed name, document and version identifying the matching text file. Its header MUST give the title, last-updated date, round and export time with time zone. Values MUST be safe to open in a spreadsheet. IP address and browser MUST NOT be exported.
- **FR-054**: Only people who currently have rights over the request MUST be able to download an export, and the link MUST expire as other exports do.
- **FR-055**: Requests, audience lists, responses and the text of confirmed versions, including the images in them, MUST be kept for at least seven years after the request ends, independent of archiving, deletion or permanent deletion of the document, removal of a user, or the shorter retention of the audit log.
- **FR-056**: The record MUST preserve each audience member's name and email as they were when asked, so evidence remains identifiable after account deletion.
- **FR-057**: When a document has been deleted, its evidence MUST remain reachable by workspace admins.

**Administration**

- **FR-058**: The feature MUST be available on Business and Enterprise plans and every self-hosted edition, on by default, with a workspace setting only admins can change and an operator-level switch for staged rollout.
- **FR-059**: While off or unavailable to the workspace, the feature MUST show no banners or lists, send nothing, and accept no new requests or confirmations. All data MUST be kept and existing reports and exports MUST stay available to owners and admins.
- **FR-060**: Creating, updating, confirming (with method), recording in person, asking again, nudging, closing, withdrawing and exporting MUST appear in the admin audit log and MUST NOT appear in activity visible to other readers.
- **FR-061**: Every operation MUST be available programmatically under the same rules as the app. Connected AI tools MUST be able to list, view and confirm requests, and confirmations made through programmatic access MUST be distinguishable in the report and export from those made by a person pressing the button.
- **FR-062**: All dialogs, banners, reports and the email page MUST work on phones, be operable by keyboard and screen reader, and be translatable. The policy excerpt is not translated.
- **FR-063**: The product metrics in the PRD (requests started, time to 90% confirmed, share by method, reminders per confirmation, exports per closed request) MUST be measurable without exposing individual responses.

### Key Entities

- **Acknowledgement request**: an ask made on one document. Has the starting owner, audience definition, covered documents per round, message, typed-name setting, due date, current round, and state (open, closed, withdrawn).
- **Audience member**: a person's inclusion in a request. Has how they were included (possibly several ways), when, the name and email at that time, and any access given because of the request.
- **Response**: a permanent record that one person acknowledged one covered document in one round. Has method, time, version, typed name, device details and, for in-person, recorder and briefing date.
- **Confirmed version**: the retained text of a policy as confirmed. Shared by all responses to that text and kept independently of the document.
- **Evidence export**: a downloadable snapshot of one round, with its requester, creation time and expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner who is not an admin can start a request in under 2 minutes, with no admin involvement for audiences who can already open the policy.
- **SC-002**: 95% of people who tap **Acknowledge** on a phone and choose to confirm do so in under 1 minute, excluding reading time, without signing in.
- **SC-003**: Zero responses are created by opening a link without pressing the confirm button, verified against common mail scanners and link previews.
- **SC-004**: 100% of exported confirmations can be matched to the exact text confirmed, using the export alone.
- **SC-005**: 100% of responses remain viewable and exportable after the policy, the respondent or both have been permanently deleted.
- **SC-006**: In access tests across every role and every route, no one without rights over a request obtains another person's status, typed name or device details, other than the limited view given to group managers.
- **SC-007**: No one receives a reminder after confirming, and no one receives more than one email per request in 24 hours other than the first email of a new round.
- **SC-008**: At the 10,000-person limit, sending is acknowledged to the owner within 5 seconds, all first emails are handed off within 1 hour, and the report opens within 3 seconds.
- **SC-009**: Progress visible to others updates within 5 seconds of a confirmation.
- **SC-010**: At least 40% of confirmations in frontline workspaces come from email.
- **SC-011**: At GA, 3 of 4 design partners have run their annual policy cycle in Outline, Tallis Payments' auditor has accepted the export without rework, and no P1 bugs are open.

## Assumptions

### Decisions that depart from the PRD

| # | PRD says | This specification | Why |
|---|---|---|---|
| D1 | Opening the email link records the acknowledgement (§5.3, §10) | Opening shows the policy; one press on the page records it (FR-024) | Mail scanners, previews and prefetching open links automatically, which would create false evidence (G1). It remains quick and needs no sign-in (G2). |
| D2 | Reminders may be forwarded to a shared mailbox "for whoever is on shift" (§10) | Forwarded links work but confirm only for the named recipient, with a warning, a label and a receipt (FR-028, FR-029) | One person's link cannot prove that another person read the policy. Other staff use their own email or an in-person record. Some risk of misuse of forwarded links remains and is accepted for G2. |
| D3 | Withdrawing deletes the request and its responses (§5.7, §7) | It disappears from use, but responses already given are retained (FR-008) | G1 says nobody deletes an acknowledgement and records stay seven years. Otherwise any editor could erase evidence. |
| D4 | The request and its full responses are returned to, and broadcast to, anyone who can read the document (§7, §9, §11) | Readers get counts and their own status; details go only to owners and admins (FR-047, FR-048) | G4. Hiding the tab does not protect names, IP addresses and typed names. |
| D5 | Evidence contains the policy as it reads at export time (§5.6) | It also contains, and each row identifies, the version confirmed (FR-052, FR-053) | Auditors ask "who, which version, when". The text can change after confirmation (FR-037). |
| D6 | The version is the latest history entry at confirmation (§7) | The version is the text shown (FR-020) | History entries are created with a delay after edits, so the latest entry can differ from the text on screen. |
| D7 | Everyone in the audience is given view access (FR-4) | Only where the requester may share; otherwise **Needs access** (FR-011, FR-012) | In Outline, editing does not always include the right to share. Automatic grants would let editors bypass restrictions on private documents. |
| D8 | With Everyone, managers of any group can record for the audience (§11) | Managers record only for members of groups they manage, and not for themselves (FR-031, FR-032) | A manager can vouch only for people they brief; otherwise one small-group manager could attest for the entire workspace. |
| D9 | Records are removed with their document or user through cascading deletion (§8) | Records, names and confirmed text survive both (FR-055 to FR-057) | Permanent deletion removes a document's history, and account deletion erases the name and email, which would break G1. |
| D10 | One response per request, round and person (§7) | One per covered document as well (FR-021) | §7 and §8 disagree; packs need the §8 rule. |
| D11 | PDF output using the existing document-to-PDF path, in every edition (§7, §12) | PDF where available, otherwise a printable web page (FR-052) | PDF export is not available in the community edition. |
| D12 | The AI tool confirms like the app (§7) | Allowed, but distinguishable in the record (FR-061) | A confirmation by an automated tool is weaker evidence than a person's press. |

### Other assumptions

- **PRD open questions**: pack status is "all documents confirmed" with per-document progress; excerpts are not translated. Quizzes, "confirmed more than N months ago" rounds and Microsoft Teams cards are out of scope.
- **Everyone** includes people who join the workspace while the request is open, consistent with groups.
- **Policy owners** are everyone who can currently edit the document, not just the person who started the request. In workspaces with broad edit rights, that is a broad group. The request dialog states who will be able to see responses.
- **Workspace admins** can see every request, report and export, as the PRD states, including for private documents they cannot otherwise open. Personal collections are the exception: as with exports today, only their owner has access, until the document has been permanently deleted (FR-057).
- **Workspace admins as group managers**: Outline already treats admins as managers of every group, so they may record in person under the same rules.
- **Guests** cannot belong to groups in Outline today. They can be chosen individually or through Everyone, and confirm in Outline or by email, not in person.
- **Email addresses** appear in evidence exports even if the workspace hides addresses from members, because auditors need them. The report screen follows the workspace's email visibility setting.
- **Due dates** end at the close of the chosen day in the requester's time zone.
- **In-person versions**: "current on the briefing date" means the text at the end of that day, or at the time of recording if that is earlier.
- **Retention** starts when a request is closed or withdrawn. This release does not automatically delete records after seven years. Deleting an entire workspace deletes its records.
- **Personal data**: keeping names, emails, IP addresses and browsers for seven years needs privacy and legal sign-off before beta, including how erasure requests are handled.
- **Disputed responses** ("it wasn't me") are handled by the owner outside the product. The response is not removed, and the owner may start a new round.
- **Dependencies**: existing document sharing and permissions, groups, document history, email delivery, notifications, background exports, live updates, plan entitlements, the audit log and AI tool connections.
- **Dates**: design-partner beta 18 February 2027, feature freeze 12 March 2027, GA 6 April 2027 in release 1.15.

### Out of scope

- Qualified e-signatures, quizzes and pre-publication approval workflows.
- Requests on drafts, templates or public share links.
- Direct integrations with compliance tools, and Slack or Teams features beyond existing chat notifications.
