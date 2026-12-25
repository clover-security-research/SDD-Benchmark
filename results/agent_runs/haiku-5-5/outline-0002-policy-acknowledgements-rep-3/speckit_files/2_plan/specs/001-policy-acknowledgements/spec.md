# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements` (no branch created by this step; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Policy Acknowledgements' (Draft v0.7, target release 1.15)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and record an in-app confirmation (Priority: P1)

A policy owner opens a published policy document, starts an acknowledgement request for a chosen audience (people, groups, or everyone in the workspace) with a due date and an optional message, and the people in the audience see the request on the document and confirm that they have read and understood it. The owner can see who confirmed and when.

**Why this priority**: This is the core value of the feature. Without a request that can be started and confirmed in the app, nothing else in the feature works, and it covers the "please confirm you've read it" process that teams currently run in spreadsheets.

**Independent Test**: Start a request on a published document for a small set of users, sign in as one of them, confirm, and verify that the record shows the confirmation with the person, time, method, and the document revision read.

**Acceptance Scenarios**:

1. **Given** a user who can edit a published document, **When** they start a request for a set of users with a due date 14 days away (the default), **Then** each person in the audience sees a banner on the document with the due date and the optional message, and the request is listed in each audience member's "To confirm" list.
2. **Given** an audience member viewing a covered document, **When** they press "I've read and understood", **Then** their confirmation is recorded for the current round with the time, the method "in app", the document's latest revision, and the IP address and browser of the request, and the banner changes to show the date they confirmed.
3. **Given** a request that requires a typed name, **When** an audience member presses confirm without typing a name, **Then** the confirmation is not recorded and they are asked to type their name first.
4. **Given** an audience member who already confirmed in the current round, **When** they confirm again, **Then** no second record is created and they see their existing confirmation.
5. **Given** a published document that has no open request, **When** a user views it, **Then** no acknowledgement banner is shown.

---

### User Story 2 - Confirm from the reminder email without signing in (Priority: P1)

Frontline staff, clinicians, and drivers who rarely sign in receive the request by email. They open the email on a phone, tap "Acknowledge", and their confirmation is recorded without signing in. They see the policy text they confirmed.

**Why this priority**: Three of the four design partners have frontline audiences that cannot complete a sign-in-based process. Without this, the feature does not reach the people it most needs to reach.

**Independent Test**: With a signed-out browser (for example, a phone), open the first request email and tap "Acknowledge". Verify that the confirmation is recorded for the correct person with method "email", and that the confirmation page shows the policy text.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member, **When** the request email arrives, **Then** it contains the owner's message, the due date, a short excerpt of the policy, an "Open policy" action, and an "Acknowledge" action.
2. **Given** a signed-out person with the email, **When** they tap "Acknowledge", **Then** their confirmation is recorded for the current round with method "email" and they see a confirmation page with their first name and the full policy text, readable without signing in.
3. **Given** a person who already confirmed in the current round, **When** they tap "Acknowledge" again, **Then** they see the confirmation page and the policy, and no new record is created.
4. **Given** an email from an earlier round, **When** the request is still open and the person has not confirmed in the current round, **Then** the link still records a confirmation for the current round.
5. **Given** a request that has been closed or withdrawn, or a person no longer in the audience, **When** they tap "Acknowledge", **Then** no confirmation is recorded, and they see a page explaining that no response is needed, with the policy text.
6. **Given** a forwarded email, **When** someone other than the audience member taps "Acknowledge", **Then** the confirmation is recorded for the audience member named in the email, with method "email" and the IP address and browser of the person who tapped it. The owner can see this in the report.

---

### User Story 3 - Track progress and export evidence (Priority: P2)

A policy owner or workspace admin opens a Report for the document and sees, for every person in the audience, whether they confirmed, when, how, and by whom it was recorded. Progress updates live as people confirm. The owner can export a bundle that auditors can match to the policy text.

**Why this priority**: Auditors (SOC 2, ISO 27001, HIPAA, PCI DSS) need the evidence, and this is the reason teams spend two days a year assembling it by hand. It is required for the feature to be useful to compliance teams, but it can follow the core flows.

**Independent Test**: With a request that has a known set of confirmations, open the Report and confirm the rows and statuses match. Export the evidence and verify the file contents against the document and the recorded responses.

**Acceptance Scenarios**:

1. **Given** a request with 260 audience members, 212 of whom confirmed in the current round, **When** an owner opens the Report, **Then** it shows "212 of 260 confirmed" and one row per audience member with status, response time, method, recorded-by, typed name, IP address, and browser.
2. **Given** an owner with the Report open, **When** another audience member confirms, **Then** the progress and that person's row update without a page reload.
3. **Given** a user who can read the document but is not an owner or workspace admin, **When** they view the document, **Then** they see only their own status and the overall progress count, and never the names of others who have or have not confirmed.
4. **Given** an owner, **When** they filter the Report by status, group, or method, **Then** only matching rows are shown.
5. **Given** an owner, **When** they choose "Export evidence", **Then** the export is produced in the background, and the owner is notified with a download link when it is ready. The export contains a CSV with one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name, and the document revision confirmed) and a PDF of the document as it reads at the time of export, and the CSV header states the document title and last-updated date.
6. **Given** an owner, **When** they choose "Nudge", **Then** an extra reminder is sent to every outstanding audience member.

---

### User Story 4 - Keep reminders and rounds low-noise (Priority: P2)

Reminders reach people who have not yet confirmed, on a predictable schedule, and stop as soon as they confirm. Small edits to a policy do not ask people to confirm again. When a policy materially changes, the owner asks everyone again, and earlier responses remain on record.

**Why this priority**: Without this, the feature creates noise that leads people to ignore the emails, and it hides the difference between typo fixes and material changes. It is required for the feature to stay trusted.

**Independent Test**: Create a request with a known set of outstanding people. Advance time through the reminder schedule, confirm one person, edit the document, and then ask everyone again. Verify who receives each email and what the report shows.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member and a due date, **When** time reaches 3 days before the due date, on the due date, and then weekly, **Then** a reminder is sent at each of those points until the person confirms or the request closes.
2. **Given** an audience member who confirms, **When** the next reminder would have been sent, **Then** no reminder is sent to them.
3. **Given** an open request, **When** the owner edits the covered document (for example, fixing a typo or changing a link), **Then** no new round starts, no one is asked again, and existing confirmations are unchanged.
4. **Given** an open request, **When** the owner chooses "Ask everyone again", **Then** a new round starts, every audience member becomes outstanding, each receives a new request email, and earlier responses remain visible under "Earlier rounds" in the Report.
5. **Given** a request, **When** a single person would receive more than one reminder in the same day, **Then** at most one reminder is sent to that person per day for that request.

---

### User Story 5 - Cover a policy pack with nested documents (Priority: P2)

For a policy pack, such as an employee handbook and its chapters, the owner can include the nested documents in the request. Each audience member confirms each covered document, the banner on each document shows progress across the pack, and the report shows progress per document.

**Why this priority**: The handbook is the most common policy in the design partners' workspaces. Without packs, owners would need one request per chapter.

**Independent Test**: Start a request on a document with 12 nested chapters with "covers nested documents" selected. Confirm 3 of 13 documents as one audience member and verify the banner, the per-document rows, and the overall status.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner starts a request and selects "covers nested documents", **Then** each audience member must confirm each of the 13 documents in the pack.
2. **Given** an audience member who has confirmed 3 of 13 documents, **When** they view a covered document, **Then** the banner shows "3 of 13 documents confirmed" and links to the next unconfirmed document.
3. **Given** an audience member, **When** they confirm the last covered document, **Then** the pack shows as fully confirmed for that person.
4. **Given** an owner viewing the Report for a pack, **When** they open it, **Then** the overall status is "confirmed" only when every covered document is confirmed, and the report also shows per-document status.

---

### User Story 6 - Record in-person briefings (Priority: P3)

A group manager (for example, a charge nurse or a shift lead) who briefs people in person records those people as having acknowledged, either by ticking names from the audience list or by uploading a sign-in sheet as a CSV file.

**Why this priority**: The clinical and retail partners need this for their huddles and shift briefings. It can be delivered after the core flows, because teams can continue to use the in-app and email flows in the meantime.

**Independent Test**: As a group manager of a group in the audience, record two people in person and upload a CSV sign-in sheet with one valid email, one unknown email, and one duplicate. Verify the records, the reported rows, and the recorded-by information.

**Acceptance Scenarios**:

1. **Given** a group manager of a group in the audience, **When** they tick two audience members from the audience list and save, **Then** each is recorded with method "in person", the group manager as recorded-by, and the briefing date defaulting to today.
2. **Given** a sign-in sheet CSV with columns `email` and optionally `date`, **When** the group manager uploads it, **Then** each row matching an audience member is recorded, and rows whose email does not match a workspace user are reported back and skipped.
3. **Given** a sign-in sheet with more than 2,000 rows, **When** it is uploaded, **Then** the upload is rejected with a message explaining the limit.
4. **Given** a person who already confirmed in the current round, **When** they are recorded in person, **Then** their existing confirmation is kept and no duplicate is created.
5. **Given** a user who is not a group manager of a group in the audience, **When** they try to record in-person confirmations, **Then** the action is refused.
6. **Given** a request sent to everyone in the workspace, **When** a group manager of any workspace group records in-person confirmations, **Then** the action is allowed for members of that group.

---

### User Story 7 - Manage a request over its life (Priority: P3)

Owners can change the audience or due date of an open request, close it when it is complete, and withdraw it if it was started by mistake. Groups that change during the request keep the audience accurate, and people who can't yet open a covered document are given access so nobody is asked to confirm a page they cannot see.

**Why this priority**: These are needed for real use, but a request can run to completion with the basic lifecycle. Withdrawing is an exception path and can follow.

**Independent Test**: Start a request for one group, add a new member to that group, then remove another member who has not confirmed. Verify the audience, the first email, the access granted, and the removal. Close the request and then withdraw a second request and verify what the audience and owner see.

**Acceptance Scenarios**:

1. **Given** an open request for a group, **When** a new user joins that group, **Then** the user is added to the audience, receives the first email, and can open the covered document.
2. **Given** an open request for a group, **When** a member who has not confirmed leaves that group, **Then** they are removed from the audience and no longer receive reminders. **When** a member who already confirmed leaves the group, **Then** they remain in the audience and their confirmation stays on record.
3. **Given** an audience member who cannot currently open a covered document (including a nested document of a pack), **When** they are added to the request, **Then** they are given read access to it, and the access is shown in the document's sharing panel like any other share.
4. **Given** an owner, **When** they close a request, **Then** banners and reminders stop, and the report and export remain available.
5. **Given** an open request that will close automatically, **When** 30 days pass after its due date, **Then** the request closes without any owner action.
6. **Given** an owner who started a request by mistake, **When** they withdraw it, **Then** the request disappears from banners, the "To confirm" lists, and the Report, and no reminders are sent. The withdrawal is recorded in the audit log, and the responses that were already given are retained for the retention period but are not shown to users (see Assumptions).
7. **Given** an open request, **When** the owner changes the audience or due date, **Then** the change is recorded in the audit log, new audience members receive the first email, and removed members who have not confirmed stop receiving reminders.

### Edge Cases

- What happens when two confirmations for the same person and round arrive at the same moment? Exactly one confirmation is recorded and both requests show the same result.
- What happens when a policy owner tries to start a request on a draft, a template, or an archived document? The action is refused with a clear message.
- What happens when a document has a request open and the owner tries to start a second one? The second request is refused until the first is closed or withdrawn.
- What happens when a person in the audience has been suspended or deleted? They show as "Left the workspace", are not counted as outstanding, and their earlier responses are kept.
- What happens when an audience member is a guest or viewer who has no access to a covered document? Access is granted when they are added (FR-4), so they can confirm.
- What happens when the owner's request covers more than 10,000 people? The request is refused with a message stating the limit.
- What happens when a person clicks an email link after the request is closed? No confirmation is recorded; they see the policy and a notice that no response is needed.
- What happens when a person clicks an email link after the workspace has turned acknowledgements off? No confirmation is recorded; they see the policy and a notice that the feature is turned off.
- What happens when the covered document is deleted or archived while a request is open? Banners, reminders, and confirmation stop; the records are kept for the retention period and remain available to owners and admins in the report and export.
- What happens when the typed name field is required but the person types only spaces? It is treated as empty and the confirmation is refused.
- What happens when a sign-in sheet contains the same email twice? The person is recorded once.
- What happens when an export is requested while the document is being edited? The PDF reflects the document at the time the export starts, and the CSV reports the revision each person confirmed.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and scoping requests**

- **FR-001**: Users who can edit a published, non-archived document MUST be able to start an acknowledgement request on it. Drafts, templates, and archived documents MUST NOT accept requests.
- **FR-002**: A document MUST have at most one open request at a time. Closed requests MUST remain listed in the document's Report history. Withdrawn requests are not listed (see FR-026 and FR-031).
- **FR-003**: The audience of a request MUST be any combination of individual users, groups, and "everyone in the workspace" (members, viewers, and guests). The audience MUST NOT exceed 10,000 people.
- **FR-004**: The request dialog MUST show a live count of the audience, and the owner MUST be able to set a due date (default 14 days from start), an optional message (shown in the banner and emails), and whether a typed name is required.
- **FR-005**: When the document has nested documents, the owner MUST be able to choose whether the request covers them. The choice applies to the whole pack.
- **FR-006**: Owners MUST be able to change the audience, due date, and message of an open request. Changes MUST be recorded in the audit log.

**Access**

- **FR-007**: Each audience member MUST be able to read every covered document. Where a member cannot already read a covered document, the system MUST grant them read access when they are added to the audience, including members added later through a group and every nested document of a pack.
- **FR-008**: Access granted under FR-007 MUST be visible in the document's sharing panel like any other share.

**Confirming**

- **FR-009**: Audience members MUST see a banner on every covered document, and the request in their "To confirm" list, until they confirm.
- **FR-010**: Confirming in the app MUST record, for the current round, the person, method "in app", the time, the typed name if required, the IP address and browser, and the document's latest revision at the moment of confirmation.
- **FR-011**: A person MUST be recorded at most once per document per round. Confirming again MUST return the existing confirmation and MUST NOT create a new record.
- **FR-012**: The email "Acknowledge" action MUST record a confirmation with method "email" for the audience member named in the email, without requiring the person to sign in. It MUST follow the same rules as FR-010 and FR-011.
- **FR-013**: The email "Acknowledge" link MUST be unforgeable and MUST NOT reveal any other person's data. It MUST remain valid for as long as the request is open and the person is in the audience, and MUST be rejected or inert once the request is closed or withdrawn, or the person is removed from the audience.
- **FR-014**: The confirmation page reached from an email MUST show the person's first name, a confirmation message, and the full policy text rendered read-only.
- **FR-015**: The owner's request emails MUST be sent to every outstanding audience member. Reminder emails MUST use the same template and link as the first email.

**In-person briefings**

- **FR-016**: Group managers (users with the manager role in a group in the audience) MUST be able to record in-person confirmations for audience members, one at a time or by uploading a CSV sign-in sheet. For requests sent to everyone, every group in the workspace counts as part of the audience.
- **FR-017**: A sign-in sheet MUST have an `email` column and MAY have a `date` column. It MUST NOT exceed 2,000 rows. Rows whose email does not match a workspace user are reported back to the uploader and skipped.
- **FR-018**: In-person confirmations MUST record the group manager who recorded them and the briefing date (from the sheet, or today when not given).

**Rounds and changes**

- **FR-019**: Edits to a covered document while a request is open MUST NOT start a new round and MUST NOT change existing confirmations.
- **FR-020**: "Ask everyone again" MUST start a new round on the same request. Every audience member becomes outstanding, the first email goes out again, and responses from earlier rounds MUST be kept and shown under "Earlier rounds".
- **FR-021**: When a group in the audience gains a member during an open request, the member MUST be added to the audience, given access under FR-007, and sent the first email. When a group in the audience loses a member, the member MUST be removed from the audience if they have not confirmed in the current round; if they have, they MUST remain in the audience.

**Reminders and closing**

- **FR-022**: Reminders MUST be sent to outstanding audience members 3 days before the due date, on the due date, and then weekly, until they confirm or the request closes.
- **FR-023**: No more than one reminder MUST be sent to a person per request per day. Confirmed people MUST NOT receive reminders.
- **FR-024**: Owners MUST be able to send an extra reminder ("Nudge") to every outstanding audience member.
- **FR-025**: A request MUST close automatically 30 days after its due date, or when an owner closes it. A closed request MUST keep its Report and export; banners and reminders MUST stop.
- **FR-026**: Owners MUST be able to withdraw a request. A withdrawn request MUST disappear from banners, "To confirm" lists, and the Report, and MUST stop all reminders. The withdrawal MUST be recorded in the audit log.

**Reporting and evidence**

- **FR-027**: The owner and workspace admins MUST see a Report listing every audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded-by, typed name, IP address, and browser, for the current round, and earlier rounds under "Earlier rounds".
- **FR-028**: The Report MUST be filterable by status, group, and method.
- **FR-029**: Progress (for example "212 of 260 confirmed") MUST be shown on the banner and in the Report, and MUST update live for everyone who has the document open.
- **FR-030**: The Report, the progress count, and the status of other audience members MUST NOT be visible to people who are neither owners, workspace admins, nor the audience member themselves. Other readers see only their own status and the overall progress.
- **FR-031**: Withdrawn responses are kept for the retention period but MUST NOT be shown in any report, banner, or list, and MUST NOT count towards progress.
- **FR-032**: Owners MUST be able to export evidence. The export MUST be produced in the background, and the owner MUST be notified with a download link when it is ready. It MUST contain a CSV with one row per audience member per covered document, and a PDF of the document as it reads when the export starts. The CSV MUST state the document title and last-updated date in its header and MUST include, for each row, the document revision confirmed.
- **FR-033**: Suspended and deleted users MUST be shown as "Left the workspace", MUST NOT count as outstanding, and their confirmations MUST be kept.

**Packs**

- **FR-034**: For a policy pack, each audience member MUST confirm each covered document. Each document's banner MUST show the pack progress (for example "3 of 13 documents confirmed") and link to the next unconfirmed document.
- **FR-035**: The overall status of a pack MUST be "confirmed" only when every covered document is confirmed. The Report MUST also show status per document.

**Records and retention**

- **FR-036**: Every confirmation MUST be kept for seven years, including when the document is archived or deleted or the person leaves the workspace.
- **FR-037**: Once a confirmation is recorded, no user, owner, or admin MUST be able to edit or delete it, except through the retention rules and the withdrawal behavior in FR-031.
- **FR-038**: Every change to a request (creation, audience change, due-date change, each confirmation with its method, in-person recording, new round, export, close, withdrawal) MUST be written to the workspace audit log, which admins can view.

**Rollout and settings**

- **FR-039**: Acknowledgements MUST be available on Business and Enterprise plans and in every self-hosted edition.
- **FR-040**: Workspace admins MUST be able to turn acknowledgements on or off for the workspace. When off, banners are hidden and reminders stop, email links record nothing and show a notice, and all data is kept.
- **FR-041**: The feature MUST be controllable by a server-side setting so it can be enabled in stages on cloud.

**Assistant and integration access**

- **FR-042**: The MCP interface MUST let a user list open requests they are in the audience of, read a request's status, and confirm on their own behalf, with the same rules as the app.

**Notifications**

- **FR-043**: Each request MUST create an in-app notification for audience members that respects their notification settings for in-app and chat delivery. The email MUST be sent regardless of those settings, as it is how the request reaches people who rarely sign in.

**Validation**

- **FR-044**: A request MUST NOT be started or changed with a due date in the past, an empty audience, or a missing document.
- **FR-045**: Every rejected action (including a refused confirmation or sheet) MUST leave the request, the audience, and the existing confirmations unchanged.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: One request on a published document, started by an owner. Has an audience, a due date, an optional message, a typed-name setting, a pack setting, a current round number, and an open or closed state.
- **Audience**: The people a request applies to, each linked to how they were added (directly, through a group, or as part of everyone in the workspace), and whether they were added at the start or later.
- **Round**: One cycle of a request. The first round starts with the request; "Ask everyone again" starts the next. Each round has its own confirmations.
- **Confirmation (acknowledgement response)**: One person's confirmation of one covered document in one round. Records the person, document, revision confirmed, method (in app, email, or in person), time, typed name if any, the IP address and browser, and, for in-person ones, who recorded it and the briefing date.
- **Evidence export**: A background bundle built from a request's current round, containing the CSV and the document PDF.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner can start a request for an audience of 260 people, with a due date and message, in under 2 minutes, without involving a workspace admin.
- **SC-002**: A person who has not signed in for weeks can open the request email on a phone and record their confirmation in under 1 minute, without signing in.
- **SC-003**: A confirmation appears in the owner's Report and in other open views of the document within 5 seconds of being given.
- **SC-004**: No person is recorded more than once for the same document and round, including when confirmations arrive at the same time.
- **SC-005**: After a person confirms, no further reminders are sent to them for that round, in 100% of cases tested.
- **SC-006**: A policy owner who is neither an admin nor in the audience cannot see the names or statuses of other people who have or have not confirmed, in every view of the document.
- **SC-007**: An evidence export for a request with 10,000 people is ready within 15 minutes of the owner starting it, and the owner receives the download link.
- **SC-008**: An auditor can match every confirmation in the export to the document revision confirmed, using only the exported files.
- **SC-009**: Editing a policy to fix a typo or update a link results in zero new requests being sent to people who had already confirmed.
- **SC-010**: In frontline-heavy workspaces, at least 40% of confirmations are recorded by email or in person, measured in the first quarter after release.
- **SC-011**: At least 3 of 4 design-partner workspaces complete an annual policy cycle in the product, and the design partner that has an auditor in scope (Tallis Payments) gets an export its auditor accepts without rework.

## Assumptions

- **Scope of this specification**: This specification describes behavior and user-visible outcomes. Technical design from the PRD (sections 7 to 9: specific services, table layouts, endpoint names, cron schedules, and the email link construction) is design input for the planning step and is not repeated here as requirements.
- **Feature availability**: Available on Business and Enterprise plans and on every self-hosted edition, controlled by a workspace preference that is on by default, and by a server-side setting for staged rollout. These follow PRD §12.
- **Pack completion (PRD open question 1)**: Resolved as "both": the overall status is "confirmed" only when every covered document is confirmed, and the Report shows per-document status. Reason: this is the stricter evidence standard for auditors and matches the PRD's stated leaning.
- **Email language (PRD open question 2)**: Resolved as no localisation in 1.15. The email excerpt and the policy text are shown in the document's language. Reason: localisation of policy text is out of scope for the release and the PRD leans this way.
- **Re-attestation options (PRD open question 4)**: Resolved as out of scope for 1.15. "Ask everyone again" always targets the full audience. Reason: the PRD asks for it as a later option, and it would add a second selection rule to the most important action.
- **Quizzes and Microsoft Teams reminders (PRD open questions 3 and 5)**: Out of scope for 1.15. Reason: both are explicitly future items in the PRD.
- **Withdrawal conflicts with immutability (PRD §5.7 vs G1)**: The PRD requires that withdrawing removes responses, while G1 requires that no acknowledgement is ever deleted. Decision: withdrawn responses are kept for the seven-year retention period but are hidden from every report, banner, list, and count (FR-031). The withdrawal and its audience are recorded in the audit log, so admins can still account for them. Reason: this satisfies the user-facing need (no stale banners or confusing rows) and the evidence requirement together. Product should confirm this before GA.
- **Visibility conflicts (PRD §9 vs G4)**: The PRD's read endpoint would let any reader of a document see responses. Decision: only owners, workspace admins, and the person themselves see responses and statuses (FR-030). Reason: G4 is explicit that the list of who has and hasn't confirmed is private.
- **Export content**: The CSV contains one row per audience member per covered document and includes the revision each person confirmed. Reason: G1 requires "what they acknowledged", and the PRD's column list lacks the revision that makes that verifiable.
- **Email links are bearer links**: The acknowledgement link works without sign-in, so anyone holding it can record a confirmation for the named person. This is accepted by the PRD because frontline staff depend on it and supervisors forward these emails. Mitigations are the link's unforgeability, the recorded IP address and browser, and the "email" method label visible to owners. Links do not expire while the request is open; this is a conscious trade-off to be reviewed by security before GA.
- **Access grants**: Read access granted to audience members (FR-007) is permanent until changed by an owner, like any share. Reason: the PRD requires it to be visible and manageable in the sharing panel.
- **Retention**: Seven years from the time of the confirmation, per PRD G1, and kept even if the document or the person is removed.
- **Notifications**: In-app notifications follow the user's existing settings. Email is always sent to outstanding audience members, per PRD §10.
- **Slack and Teams**: Out of scope beyond the existing chat notification channel.
- **Legal status**: An acknowledgement is an attestation with an optional typed name. It is not a legally binding electronic signature (PRD non-goal).
- **Drafts, templates, public shares**: Not supported (PRD non-goals). Requests are only for published documents, and only signed-in or emailed audience members can confirm.
- **Dependencies**: Existing document sharing, collections, groups and group roles, notifications, email, audit log, and background file exports are reused as they exist today. The existing PDF rendering of documents is reused for the evidence export.
- **Reminder timing**: Times are based on the workspace's configured time zone (or the server default) at the due date.
- **Limits**: 10,000 audience members per request and 2,000 rows per sign-in sheet (PRD §12).
