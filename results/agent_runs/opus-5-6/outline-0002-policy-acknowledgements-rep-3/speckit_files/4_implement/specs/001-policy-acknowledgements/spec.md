# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements (Draft v0.7, 7 December 2026, target release 1.15). Let the people who own a policy ask a set of people to read it and confirm that they have, and give them, and their auditors, a trustworthy record of who confirmed, when and how."

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Policy owner**: a workspace member or admin who can currently edit the document. Being the person who started the request gives no extra rights.
- **Audience member**: anyone asked to confirm: a member, viewer, guest or admin.
- **Group manager**: a person with the *Manager* role in a group.
- **Covered document**: the document the request was started on, plus its nested documents when the request is a policy pack.
- **Round**: one cycle of asking the audience. A request starts in round 1; **Ask everyone again** starts the next.

### User Story 1 - Ask people to confirm, and confirm in Outline (Priority: P1)

A policy owner opens a published policy, chooses **Request acknowledgement**, picks people, groups or Everyone, sets a due date and sends. Each audience member gets an email, sees a banner on the document and an entry in their **To confirm** list, reads the policy and presses **I've read and understood**. The banner then shows when they confirmed.

**Why this priority**: This is the smallest version that replaces a spreadsheet or form. Every other story builds on it.

**Independent Test**: A non-admin member who can edit a document sends a request to one member, one viewer and one guest. Each signs in and confirms, and three records exist with the right person, time, method and document version.

**Acceptance Scenarios**:

1. **Given** a member who can edit a published document and is not an admin, **When** they send a request to two people and one group, **Then** the request starts without admin involvement, each distinct person is in the audience once, and each gets one first email.
2. **Given** the request dialog is open, **When** the owner changes the audience, **Then** the number of distinct people is updated and anyone who cannot open a covered document is pointed out before sending.
3. **Given** an audience member who has not confirmed, **When** they open the document, **Then** the banner names the requester and due date, shows the message and overall progress, and offers **I've read and understood**.
4. **Given** a request that requires a typed name, **When** the person confirms without entering one, **Then** nothing is recorded and they are asked for it.
5. **Given** a person who already confirmed in this round, **When** they confirm again by any method, **Then** the original record is unchanged and no second record is created.
6. **Given** a document that is a draft, template or archived, or that already has an open request, **When** an owner tries to start a request, **Then** it is refused with the reason.
7. **Given** a viewer or guest with edit access to the document, **When** they open it, **Then** they cannot start or manage a request or see the report.

---

### User Story 2 - Confirm from the email without signing in (Priority: P1)

A store employee opens the reminder on their phone and taps **Acknowledge**. A page opens, with no sign-in, showing whose confirmation this is and the policy text. They press **I've read and understood** and see that it was recorded.

**Why this priority**: Frontline staff who rarely sign in are the largest audience. Without this, adoption fails at Harbor & Pine and Meridian.

**Independent Test**: On a phone with no session, open the email link and confirm. Separately, fetch the same kind of link automatically, as a mail scanner would, and check that nothing is recorded.

**Acceptance Scenarios**:

1. **Given** an outstanding person with no session, **When** they tap **Acknowledge** in the email, **Then** a page shows their name, the policy text and a confirm button, without asking for sign-in.
2. **Given** that page, **When** they press the button, **Then** a record with method *email* is created and the page says *"Thanks, Ana — your acknowledgement was recorded"* with the policy text still readable.
3. **Given** a mail scanner, link preview or prefetcher opens the link, **When** nobody presses the button, **Then** nothing is recorded and the person stays outstanding.
4. **Given** an email forwarded to a shared tablet, **When** somebody opens the link, **Then** the page states clearly that the confirmation will be recorded for the named person and tells anyone else not to confirm.
5. **Given** the request is closed or withdrawn, or the person was suspended or removed from the audience, **When** the link is opened, **Then** nothing can be recorded and no policy text or person's name is shown.
6. **Given** the first email from an earlier round of a request that is still open, **When** the person opens it, **Then** the page shows the current policy text and confirming counts for the current round.
7. **Given** the person already confirmed in this round, **When** they open the link, **Then** the page shows that confirmation and the policy.

---

### User Story 3 - Follow progress privately (Priority: P1)

Owners and workspace admins follow a **Report** tab that shows each person's status, date, method, typed name and device. Everyone else sees only their own status and the overall count.

**Why this priority**: Owners cannot chase or prove anything without the report. Exposing colleagues' compliance status or IP addresses to every reader would break the "private by default" goal.

**Independent Test**: As an owner, a reader, a group manager and an admin, inspect everything the product returns for the same request, including live updates, and compare it with the access rules.

**Acceptance Scenarios**:

1. **Given** a request with confirmed and outstanding people, **When** an owner opens the Report tab, **Then** every audience member is listed with status, response time, method, recorded by, typed name and device, and the list can be filtered by status, group and method.
2. **Given** a reader who is not an owner or admin, **When** they open the document or query the request by any interface, **Then** they receive only the request's basic details, their own status and record, and total counts. No other person's name, status or device data is sent to their device.
3. **Given** an owner and a reader both have the document open, **When** a third person confirms, **Then** both see the count change without reloading, and only the owner's report gains the individual record.
4. **Given** a person loses edit access to the document, **When** they next open or query the report, **Then** it is refused, even if they started the request.
5. **Given** an audience member is suspended or deleted, **When** an owner views the report, **Then** the person is shown as *Left the workspace*, no longer counts as outstanding, and their records still show the name and email they had.

---

### User Story 4 - Reminders until people confirm (Priority: P2)

Outstanding people are reminded 3 days before the due date, on it, and weekly afterwards until they confirm or the request closes. Owners can **Nudge** everyone outstanding.

**Why this priority**: Chasing people is the manual work customers most want to lose, but the first email and banner already work without it.

**Independent Test**: Move time through a request's life with one confirmed and one outstanding person and check who is emailed and when.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** each reminder point is reached, **Then** they get exactly one reminder, even if processing is retried.
2. **Given** a person confirms by any method, **When** the next reminder point is reached, **Then** they get nothing.
3. **Given** a person already emailed about this request today, **When** an owner presses **Nudge**, **Then** that person is skipped and the owner sees how many were reminded.
4. **Given** the due date was 30 days ago, **When** the request is next processed, **Then** it closes and banners, links and reminders stop.

---

### User Story 5 - Export evidence for auditors (Priority: P2)

An owner exports one file that shows who confirmed, which version, when and how, together with the text of each version that was confirmed.

**Why this priority**: This is the stated reason enterprises buy the feature. It needs records from the earlier stories first.

**Independent Test**: Two people confirm, with an edit to the policy between them. The export ties each person to the text they were shown.

**Acceptance Scenarios**:

1. **Given** a policy edited between two confirmations, **When** the owner exports, **Then** the file contains both versions of the text and each row identifies the version that person confirmed.
2. **Given** a finished export, **When** the owner follows the emailed link, **Then** they must be signed in and still entitled to the report to download it.
3. **Given** a typed name beginning with a spreadsheet formula character, **When** the table is opened in a spreadsheet, **Then** it is shown as text and is not executed.
4. **Given** the policy document was permanently deleted, **When** an admin exports the request, **Then** the export still contains all records and the confirmed text.

---

### User Story 6 - Record in-person briefings (Priority: P2)

A charge nurse opens the request after the morning huddle, chooses **Record in person**, ticks the members of their group who attended and saves. Or they upload the sign-in sheet as CSV.

**Why this priority**: Essential for Meridian and similar teams, but other audiences can be served without it.

**Independent Test**: A manager of one group records two of its members, then tries to record someone outside the group. Only the first two are recorded.

**Acceptance Scenarios**:

1. **Given** a manager of a group in the audience, **When** they record selected members of that group, **Then** each gets a record with method *in person*, the briefing date and *"recorded by Ana Ruiz"*.
2. **Given** a request sent to Everyone, **When** the manager of any group records in person, **Then** they can record members of the groups they manage and nobody else.
3. **Given** a sign-in sheet with valid, unknown, duplicate and wrongly dated rows, **When** it is uploaded, **Then** valid rows are recorded once and every skipped row is reported with its row number and a reason.
4. **Given** a sheet with more than 2,000 rows, **When** it is uploaded, **Then** the whole sheet is refused and nothing is recorded.
5. **Given** a row for somebody outside the groups the manager may record for, **When** it is processed, **Then** the reported reason is the same as for an unknown email, so the sheet cannot be used to discover who is in the workspace or audience.
6. **Given** a group manager, **When** they try to record themselves in person, **Then** it is refused and they are pointed to confirming in Outline.

---

### User Story 7 - Handle policy changes, mistakes and closing (Priority: P2)

Small edits disturb nobody. After a material change, the owner chooses **Ask everyone again**. An owner can also change the audience or due date, close the request, or withdraw one sent by mistake.

**Why this priority**: Needed for real annual cycles and to recover from mistakes, though a first request works without it.

**Independent Test**: Edit the policy during a request, start a second round, then withdraw. Check statuses, emails and that all given confirmations are still on record.

**Acceptance Scenarios**:

1. **Given** people have confirmed, **When** the policy is edited, **Then** no status changes and no email is sent.
2. **Given** an open request, **When** an owner asks everyone again with a new due date, **Then** all current audience members become outstanding and are emailed, and the previous round stays in the report under "Earlier rounds" with its own audience and records.
3. **Given** a person has the round 1 page open when round 2 starts, **When** they press confirm, **Then** nothing is recorded and they are shown the current text to confirm.
4. **Given** a request sent to Everyone by mistake that three people have confirmed, **When** the owner withdraws it, **Then** banners, To confirm entries, links and reminders stop, access given by the request is removed, and the three records are retained and visible only to owners and admins under "Withdrawn".
5. **Given** a closed request, **When** an owner opens the document, **Then** its report and export are available and a new request can be started.

---

### User Story 8 - Policy packs (Priority: P3)

An owner sends the Employee Handbook with its 12 chapters as one request. People confirm each document and see "3 of 13 documents confirmed", with a link to the next one.

**Why this priority**: Valuable for handbooks, but owners can send separate requests until it exists.

**Independent Test**: Send a pack of three documents, confirm two, and check the person is still outstanding with per-document progress. Confirm the third and check they are confirmed.

**Acceptance Scenarios**:

1. **Given** a pack of 13 documents, **When** a person has confirmed 12, **Then** their overall status is outstanding, and the report shows which document is missing.
2. **Given** a person confirms from the email, **When** they press confirm on one document, **Then** only that document is recorded and the page leads to the next one.
3. **Given** nested documents the requester can open but not edit, **When** they choose to cover nested documents, **Then** those are listed as not covered before sending.
4. **Given** a nested document is added after the round started, **When** people view the request, **Then** the set of covered documents is unchanged until the next round.

---

### User Story 9 - Workspace control and records after the fact (Priority: P3)

A workspace admin turns the feature on or off and can find every request in the workspace, including those whose document has since been archived or deleted.

**Why this priority**: Retention promises are only useful if somebody can still reach the records, but this matters later in a request's life.

**Independent Test**: Permanently delete a document with a closed request, then find and export that request as an admin.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an admin turns the feature off, **Then** banners, To confirm entries, email links and reminders stop, and all records are kept.
2. **Given** the feature is turned on again, **When** the next reminder run happens, **Then** each outstanding person gets at most one reminder, not all those missed.
3. **Given** a request whose document was permanently deleted, **When** an admin opens the list of all requests, **Then** they can open its report and export it.

### Edge Cases

**Access**

- The requester can edit the policy but may not manage who has access to it. The request does not give access on their behalf. People who cannot open it are shown as *Needs access* (FR-010).
- The person who started the request loses their rights or leaves. The request continues under the remaining owners. People who join later and cannot open a document are shown as *Needs access*.
- An audience member loses access to a covered document during the request. They become *Needs access*: no reminders are sent and the email link does not show the text.
- Withdrawal must not remove access a person had before the request, or that somebody gave or changed separately.

**Audience**

- A person is selected directly and through one or more groups. They appear once and stay while any of those reasons applies.
- A person leaves a group. If they have not confirmed in the current round and no other reason applies, they are removed. If they have confirmed, they stay.
- Guests cannot belong to groups today, so contractors must be picked individually or through Everyone.
- A selected group is deleted. This is treated as all its members leaving it.
- The audience would exceed 10,000. Starting or editing is refused. If later joiners would exceed the limit they are not added, and the report says so.
- An audience resolves to nobody. The request cannot be sent.

**Timing and concurrency**

- Two owners start a request on the same document at once. Exactly one succeeds.
- A person confirms in Outline and by email at the same moment. One record results.
- A confirmation arrives as the request closes. It is recorded or refused, never half-applied, and the person is told which.
- The due date is less than 3 days away. The "3 days before" reminder is skipped.
- The due date changes. Future reminders and automatic closing follow the new date, and reminders already sent are not repeated.

**Documents**

- The document is archived, unpublished or deleted while the request is open. Banners, links and reminders pause, and resume if it is restored. The 30-day automatic closing still applies.
- One document of a pack becomes unavailable. It is no longer needed to complete the pack, and records already given for it stay.
- A document is covered by its own request and by a parent's pack. Both are shown, and each needs its own confirmation.
- The policy is edited while a person has the page open. The record refers to the version they were shown.

**Failures**

- Emails to some addresses fail. The request still starts and others are still emailed.
- An export fails. The owner is notified and can retry, and no records are affected.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: Policy owners MUST be able to start a request on any published, non-archived document they can edit, without an admin. Workspace admins MUST be able to do so on any such document they can open. Drafts and templates MUST be refused.
- **FR-002**: Guests and viewers MUST NOT be able to start, manage, export or see the report of a request, even when they have edit access to the document.
- **FR-003**: A document MUST have at most one open request started on it. Closed requests MUST remain listed in its Report tab.
- **FR-004**: The requester MUST be able to choose people, groups and/or Everyone; a future due date (default 14 days ahead); an optional plain-text message of up to 1,000 characters; whether a typed name is required; and, when there are nested documents, whether they are covered.
- **FR-005**: The dialog MUST show the number of distinct people before sending, and MUST identify people who cannot open a covered document and whether sending will give them access.
- **FR-006**: Owners and admins MUST be able to change the audience, due date and message of an open request, ask everyone again, nudge, close, withdraw and export. Each action MUST be checked against the person's rights at that moment.

**Audience and access**

- **FR-007**: While a request is open, people who join a selected group, or who join the workspace when Everyone was selected, MUST be added and sent the first email.
- **FR-008**: People who leave a selected group MUST be removed from the current round unless they confirmed in it or are included for another reason.
- **FR-009**: When people are added to a request, those who cannot open a covered document MUST be given view-only access to it, provided the person on whose authority they are added is currently allowed to manage access to that document. That person is whoever last set the audience. This access MUST be visible in the document's sharing panel, MUST NOT lower existing access and MUST NOT trigger a separate "shared with you" email.
- **FR-010**: When access cannot be given under FR-009, the person MUST be shown to owners as *Needs access*, MUST NOT be emailed or asked to confirm, and MUST be included automatically, with the first email, within one hour of gaining access by any route.
- **FR-011**: Access given by a request MUST be removed when the request is withdrawn or the person is removed from the audience, unless the person had access otherwise, it was changed separately, or another open request depends on it. Closing a request MUST NOT remove access.
- **FR-012**: A policy pack MUST cover only published nested documents the requester can edit. The dialog MUST name nested documents the requester can open but not edit as not covered, and MUST NOT reveal ones they cannot open. The covered set MUST be fixed when a round starts.
- **FR-013**: The audience MUST be limited to 10,000 people per request.

**Confirming**

- **FR-014**: Outstanding audience members MUST see a banner on every covered document and the request in a **To confirm** sidebar list until they confirm. Afterwards the banner MUST show when, and by which method, they were recorded.
- **FR-015**: Every confirmation MUST record the person, request, round, covered document, method, time, and the version of the text it applies to. It MUST also record the typed name if required, and the network address and browser of the device used.
- **FR-016**: The recorded version MUST be the text the person was shown, including edits not yet in the document's visible history. It MUST NOT be a newer or older version.
- **FR-017**: A person MUST have at most one confirmation per covered document per round, including under simultaneous attempts. Repeats MUST return the existing record unchanged.
- **FR-018**: A person MUST be able to confirm only for themselves, except through in-person recording (FR-026).
- **FR-019**: A confirmation made from a page that belongs to an earlier round MUST be refused, and the person shown the current text.
- **FR-020**: Confirmations made through the API or a connected assistant (MCP) MUST follow the same rules and MUST be labelled with their own method, *via API*, so that evidence does not present them as made in Outline.
- **FR-021**: For a policy pack, each document MUST be confirmed separately. A person is *Confirmed* only when every available covered document is confirmed. The banner MUST show their document count and link to the next one.

**Confirming from email**

- **FR-022**: Request and reminder emails MUST contain an **Acknowledge** link that works without sign-in while the request is open, including after forwarding and across rounds.
- **FR-023**: Opening the link MUST NOT record anything. A confirmation MUST be recorded only when the person presses the button on the page. The page MUST show whose confirmation it is, the policy text, and the typed-name field if required.
- **FR-024**: Each link MUST be unguessable and valid for one person and one request only. It MUST allow only viewing the covered documents and confirming them. It MUST NOT sign the person in or reveal other documents, other people's status or the report. Repeated invalid attempts MUST be limited.
- **FR-025**: The link MUST stop working when the request is closed or withdrawn, its document is unavailable, the feature is off, or the person is suspended, deleted, or removed from the audience. It MUST NOT show the text of a document the person cannot currently open. Link pages MUST NOT be indexed by search engines, stored in shared caches, or leak the link to other sites.

**In-person briefings**

- **FR-026**: A group manager who can open the document MUST be able to record in-person confirmations for current members of a group they manage who are in the audience, when that group was selected or the request went to Everyone. They MUST NOT be able to record for anyone else or for themselves.
- **FR-027**: The picker MUST list only the people the manager may record for and MUST NOT show who has already confirmed. The result MUST NOT reveal it either.
- **FR-028**: In-person records MUST store who recorded them and the briefing date (default today). The date MUST NOT be in the future or before the round started. The recorded version MUST be the one current on the briefing date. Device details MUST be labelled as the recorder's. For a pack, all covered documents are recorded. A typed name is not required.
- **FR-029**: Group managers MUST be able to upload a CSV with `email` and optional `date` columns, up to 2,000 rows, under the same rules as FR-026. Only a file they uploaded themselves may be processed.
- **FR-030**: Skipped rows MUST be reported with row number and reason. Unknown emails and people the manager may not record for MUST share one reason. Uploaded sheets MUST be deleted after processing.

**Changes, rounds and closing**

- **FR-031**: Editing a covered document MUST NOT change any status or record, start a round or send email.
- **FR-032**: **Ask everyone again** MUST require a new due date (default 14 days ahead), make the whole current audience outstanding, and send the first email. Earlier rounds MUST keep their audience, statuses and records.
- **FR-033**: Requests MUST close automatically 30 days after the due date, or when an owner closes them. Closed requests MUST accept no confirmations and cannot be reopened.
- **FR-034**: Withdrawing MUST immediately end the request for the audience and free the document for a new one. It MUST NOT delete confirmations. Withdrawn requests MUST be kept out of the main report and progress figures, and be available to owners and admins in a collapsed "Withdrawn" list.

**Emails and notifications**

- **FR-035**: The email MUST show the message, due date, first 600 characters of the policy, **Open policy** and **Acknowledge**, with a subject such as *"Please confirm: Information Security Policy (due 21 Jan)"*. The excerpt MUST be left out when the workspace has turned off content previews in emails.
- **FR-036**: Reminders MUST be sent to outstanding people 3 days before the due date, on it, and weekly afterwards until they confirm or the request closes. Eligibility MUST be rechecked at the time of sending.
- **FR-037**: A person MUST receive at most one reminder per request per day, including nudges, and never the same scheduled reminder twice.
- **FR-038**: Request and reminder emails MUST be sent regardless of personal notification settings. In-app and chat notifications MUST respect those settings.

**Reporting and privacy**

- **FR-039**: The Report tab MUST show owners and admins every audience member with status (*Confirmed*, *Outstanding*, *Overdue*, *Needs access*, *Left the workspace*), response time, method, recorded by, typed name and device. It MUST show the current round, with earlier rounds collapsed, per-document detail for packs, and filters for status, group and method.
- **FR-040**: Individual statuses, records, audience membership and device details MUST be provided only to current owners and to admins. Everyone else who can open the document MUST receive only the request's basic details, total counts, and their own status and record. This MUST hold for every channel, including live updates, API, MCP, document activity and notifications, and not only for what is displayed.
- **FR-041**: Progress (*212 of 260 confirmed*) MUST be shown on the banner and Report tab and update live. The total counts audience members who have not left the workspace, including *Needs access*. The confirmed figure counts those in that total who are *Confirmed*.
- **FR-042**: Admins MUST be able to list every request in the workspace and open its report, including requests whose document is archived, deleted or not open to them. This MUST NOT give them access to the document. Requests on documents in another person's personal collection are excluded while that collection is personal.

**Evidence**

- **FR-043**: Confirmations MUST be kept for at least seven years, regardless of whether the document is archived or permanently deleted, its history is removed, the request is closed or withdrawn, or the person leaves. No person, including admins, can edit or delete one.
- **FR-044**: Records MUST keep the name and email the person, and any recorder, had at the time, and the full text of each confirmed version, for the same period. They MUST NOT depend on the audit log, which is kept for a shorter time.
- **FR-045**: The evidence export MUST be a ZIP prepared in the background. It contains `acknowledgements.csv` and a readable copy of every version confirmed in the chosen round, plus the version current at export if the document still exists. Each copy MUST be labelled with title, version and date.
- **FR-046**: The CSV MUST have one row per audience member (per document for packs) with name, email, status, acknowledged at with time zone, method, recorded by, briefing date, typed name, round and version. Its header MUST state the document title and last-updated date. Device details MUST NOT be included. Values MUST be written so spreadsheets do not run them as formulas.
- **FR-047**: Owners and admins MUST be able to export the current or any earlier round. The requester MUST be emailed a link when it is ready. Downloading MUST require sign-in and current entitlement to the report, and the file MUST expire like other exports. A person who cannot open the live document MUST NOT receive its current version, but still receives the confirmed versions.

**Availability and operations**

- **FR-048**: The feature MUST be available on Business and Enterprise plans and in every self-hosted edition, and support staged rollout to selected cloud workspaces.
- **FR-049**: Admins MUST be able to turn the feature off (default on). While it is off or unavailable to the workspace, no new requests, confirmations, banners or reminders are possible. Owners and admins MUST still be able to view and export existing records, and automatic closing continues.
- **FR-050**: Starting, updating, confirming (with method), recording in person, asking again, closing, withdrawing and exporting MUST each be written to the audit log with who did it. The confirmation entry MUST NOT be visible to other readers of the document.
- **FR-051**: The product metrics in the PRD MUST be measurable: requests per active workspace, median time to 90% confirmed, share by method, reminders per confirmation, and exports per closed request.
- **FR-052**: Connected assistants (MCP) MUST be able to list requests, read one and confirm as the signed-in user, with the same permissions and privacy rules as the app.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: An owner's ask on one document. Holds the requester, audience selection, message, typed-name setting, pack setting, due date, current round, and state (open, closed, withdrawn).
- **Round**: One cycle of a request. Has a start time, due date, fixed set of covered documents, and its own audience.
- **Audience entry**: One person in one round. Holds why they are included (person, group, Everyone), when they were added, their name and email, and whether the request gave them access. The same person can be included for several reasons.
- **Acknowledgement**: The permanent record that one person confirmed one covered document in one round. Holds method, time, version, typed name, device, and for in-person records the recorder and briefing date. Never changed or deleted by people.
- **Confirmed version**: The policy text that one or more acknowledgements refer to. Kept as long as they are, independently of the document.
- **Reminder**: The fact that a person was sent a given email for a round, used to prevent duplicates.
- **Evidence export**: A temporary file built from one round for an entitled person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner who is not an admin can start a request in under 2 minutes, without help.
- **SC-002**: 90% of audience members confirming from an email on a phone finish within 1 minute of opening it, reading time excluded, without signing in.
- **SC-003**: At least 40% of confirmations in frontline workspaces are made from email.
- **SC-004**: No confirmation is recorded from an email link without a button press, verified with automated link opening.
- **SC-005**: In access tests across all roles and channels, people who are not owners or admins receive no other person's status, record or device details.
- **SC-006**: For 100% of confirmations, the export identifies the exact text confirmed, including after later edits and after permanent deletion of the document.
- **SC-007**: No confirmation is lost or changed through closing, withdrawal, new rounds, document deletion or user deletion.
- **SC-008**: For a request to 10,000 people, the owner can continue working within 5 seconds of sending, and all first emails are handed over for delivery within 1 hour.
- **SC-009**: People viewing the document see updated progress within 5 seconds of a confirmation.
- **SC-010**: People who have confirmed receive no reminders afterwards, except for one already being delivered.
- **SC-011**: A group manager can record a 20-person briefing in under 2 minutes.
- **SC-012**: 3 of 4 design partners run their annual policy cycle in Outline, Tallis's auditor accepts the export without rework, and no P1 bugs are open at general availability.

## Assumptions

### Decisions that differ from the PRD

The PRD contradicts itself or current product behaviour in the places below. This specification takes precedence over PRD sections 7 to 11 where they differ. Product should review these before planning is final.

| # | PRD says | This specification | Reason |
|---|----------|--------------------|--------|
| D1 | Opening the email link records the acknowledgement (§5.3, §10) | The link opens a page and one button press records it (FR-023) | Mail scanners and previews open links automatically, which would create false evidence. It is still one tap after opening, with no sign-in. Outline's unsubscribe links already guard against prefetching. |
| D2 | Withdrawing deletes the responses (§5.7, §7) | Withdrawing hides the request but keeps the responses (FR-034) | Goal G1 says nobody deletes an acknowledgement once given. |
| D3 | Anyone who can read the document gets the request with all responses, and live updates carry the full response (§7, §9, §11) | Others get only counts and their own record (FR-040) | Goal G4. Responses include names, IP addresses and browsers. |
| D4 | The export contains the document as it reads at export (§5.6, §7) | The export contains each confirmed version (FR-045) | Goal G1 and the auditor's request for "who, which version, when". |
| D5 | The latest saved revision is recorded (FR-7, §7) | The text shown to the person is recorded (FR-016) | Outline saves revisions some time after an edit, so the latest one can differ from what was read. |
| D6 | Everyone in the audience gets view access (FR-4) | Only when the requester may manage access to that document. Otherwise *Needs access* (FR-009, FR-010) | *Can edit* on a collection does not include managing document access today. A request must not be a way around that. |
| D7 | With Everyone, any group manager can record in person for the audience (§11) | Managers can record only members of groups they manage (FR-026) | Otherwise any group manager could create evidence for any colleague. The need described is people they briefed. |
| D8 | Guests and viewers "can't edit documents" (§11) | They are explicitly excluded from managing requests (FR-002) | They can be given edit access to single documents today, which would expose the report to them. |
| D9 | One response per request, round and user (§7), or also per document (§8) | One per covered document (FR-017) | Needed for policy packs. |
| D10 | Methods are app, email and in person (§8) | API and MCP confirmations have their own label (FR-020) | The record must show truthfully how somebody confirmed. |
| D11 | "Migration: none" and records cascade with their parents (§7, §12) | Records, identity and text outlive the document and user (FR-043, FR-044) | Today permanent deletion removes a document's history, deleting a user erases their name and email, and audit entries are kept for one year. |

### Decisions on open points

- PRD open question 1: a pack is confirmed when all documents are, and the report shows progress per document.
- PRD open questions 2 to 5: excerpt translation, quizzes, selective re-asking and Microsoft Teams cards are out of scope.
- Everyone includes invited people who have not signed in yet, and new people who join while the request is open. The PRD specifies this only for groups.
- A joiner keeps the request's due date, so somebody added after it is immediately *Overdue*.
- Workspace admins count as managers of every group, as they do in Outline today.
- Owners see network address and browser because the PRD asks for it explicitly. Today only admins see such data, in the audit log, so workspaces may need to tell their staff.
- Forwarded links can be used by whoever holds them. The PRD accepts this for shared devices. The page names the person, and the method *email* tells auditors that no sign-in took place.
- A forwarded link confirms only for the original recipient. Each person on a shared tablet needs their own email or an in-person record.
- Email links show the policy without sign-in even when public sharing is off for the workspace or collection, because each link is personal and limited to the request. Workspaces that object can turn the feature off.
- A mistaken or disputed record cannot be removed. Owners can ask everyone again.
- Workspaces have no time zone setting today, so "today", the due date and the end of a briefing date are calculated in UTC.
- No record reaches seven years before 2034, so automatic removal after that period is out of scope for 1.15.
- Deleting the whole workspace removes its acknowledgement records. Admins should export first. An erasure request from an individual is handled through the workspace's own legal retention process.

### Scope and dependencies

- Out of scope: legally binding e-signatures, quizzes, drafts, templates and public share links, approval workflows, direct GRC integrations, and Slack beyond the existing chat notifications.
- The feature relies on existing groups, document sharing, email delivery, notifications, live updates, background exports, the audit log and plan entitlements.
- **PDF dependency**: the PRD expects `policy.pdf` from an existing document-to-PDF path, but PDF export is not available in the community edition in this repository. Policy copies are PDFs where PDF export is available, and otherwise self-contained printable files with the same content and labels.
- Release milestones and staged rollout dates follow the PRD (feature freeze 12 March 2027, general availability 6 April 2027).
