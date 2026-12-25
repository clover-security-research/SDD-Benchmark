# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Policy Acknowledgements PRD (Draft v0.7): let the people who own a policy ask people, groups or everyone to read a published document and confirm they have, with banner, one-tap email confirmation, reminders, in-person recording by group managers, a report and an auditor-ready evidence export."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a request and confirm in the app (Priority: P1)

A policy owner (anyone who can edit the document) opens a published document, chooses **Request acknowledgement**, picks an audience (people, groups, or Everyone in the workspace), sets a due date (default 14 days), an optional message, whether a typed name is required, and whether nested documents are covered. Audience members see a banner on the document with **I've read and understood**; after confirming, the banner shows when they confirmed. A **To confirm** list in the sidebar shows what is waiting for them.

**Why this priority**: This is the core loop. Without it there is nothing to email, report or export.

**Independent Test**: As an editor, start a request to two users on a published document; sign in as one of them, see the banner and the To confirm entry, confirm, and verify the banner changes and the entry disappears.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit, **When** they start a request with a due date and audience, **Then** a live audience count is shown before sending, and after sending every audience member sees the banner with the owner's message and due date.
2. **Given** a request that requires a typed name, **When** an audience member presses the confirm button, **Then** they must enter a name first, and the name is recorded with the confirmation.
3. **Given** an audience member who already confirmed in the current round, **When** they confirm again, **Then** nothing new is recorded and the existing confirmation is returned.
4. **Given** a draft, template, archived document or public share link, **When** an owner looks for the option, **Then** a request cannot be started and no banner is shown.
5. **Given** a document that already has an open request, **When** an owner tries to start another, **Then** it is refused and they are directed to the open request.
6. **Given** a user who can only view documents (viewer or guest), **When** they open the document menu, **Then** they cannot start requests, but can be in an audience and confirm.
7. **Given** an audience member who cannot currently open a covered document, **When** they are added to the request, **Then** they get view access first, so the banner never points at a page they cannot open. The dialog tells the owner that view access will be granted.

---

### User Story 2 - One-tap confirmation from email without signing in (Priority: P1)

Every outstanding audience member receives an email with the owner's message, the due date, the first 600 characters of the policy, an **Open policy** button and an **Acknowledge** button. Frontline staff on a phone, who are not signed in, can confirm in under a minute without a password.

**Why this priority**: This is the differentiator for frontline and contractor users and the main driver of completion rates.

**Independent Test**: Send a request, open the Acknowledge link in a browser with no Outline session, complete the one step shown, and verify a confirmation with method "email" appears in the report.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member with no session, **When** they open the Acknowledge link, **Then** they see who they are confirming as, the policy text read-only, and a single confirm action; no sign-in is requested.
2. **Given** an automated link scanner or mail client that merely loads the link, **When** it loads the page, **Then** no acknowledgement is recorded; only an explicit confirm action by a person records it.
3. **Given** a request that requires a typed name, **When** confirming from email, **Then** the typed name is required there too.
4. **Given** a person who already confirmed in this round, **When** they open the link, **Then** the page shows their existing confirmation and the policy, and records nothing new.
5. **Given** a request that is closed, withdrawn, a feature that is switched off for the workspace, or a recipient who has left the workspace, **When** the link is opened, **Then** no acknowledgement can be recorded and the page explains why.
6. **Given** a link with a missing, altered or other person's token, **When** opened, **Then** nothing is revealed or recorded.
7. **Given** a request for a policy pack, **When** a person confirms from email, **Then** the page lets them confirm each covered document explicitly; the confirmation is recorded only for documents they act on.
8. **Given** an old link from the first email, **When** the request is still open, **Then** it still works for the current round.

---

### User Story 3 - Follow progress and export evidence (Priority: P1)

Owners and admins see a **Report** tab next to the document's History listing every audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), time, method, recorded by, typed name and device (IP address and browser). They can filter by status, group and method, send a **Nudge** to everyone outstanding, see earlier rounds and closed requests, and **Export evidence** as a file delivered by email when ready, for auditors.

**Why this priority**: Evidence is the stated reason customers want this (G1).

**Independent Test**: With a mix of confirmed and outstanding people, open the Report, filter, export, and check the file contents against the report.

**Acceptance Scenarios**:

1. **Given** an owner or workspace admin, **When** they open the Report tab, **Then** they see one row per audience member for the current round and a collapsed "Earlier rounds" section.
2. **Given** someone who is not an owner or admin, **When** they view the banner, **Then** they see only their own status and aggregate progress (for example "212 of 260 confirmed"); never other people's names, statuses, IP addresses or browsers. Live updates delivered to such viewers carry only aggregate progress.
3. **Given** people confirming while the Report or banner is open, **When** a confirmation is recorded, **Then** progress updates for everyone viewing without a reload, and per-person rows update only for owners and admins.
4. **Given** an export request, **When** it finishes, **Then** the owner gets an email with a download link to a ZIP containing a spreadsheet-readable list and a PDF of the document as it reads at export time. The list has one row per audience member with name, email, status, time acknowledged, method, recorded by, typed name, round and the document version acknowledged, headed with the document title and last-updated date.
5. **Given** names or typed names that begin with characters spreadsheets treat as formulas, **When** exported, **Then** they are neutralized so opening the file cannot run formulas.
6. **Given** suspended or deleted users, **When** shown in the report, **Then** they appear as "Left the workspace", are excluded from the outstanding count, and keep their responses.
7. **Given** an outstanding group of people, **When** an owner presses Nudge, **Then** every outstanding person gets an extra reminder, subject to the one-reminder-per-person-per-day limit.

---

### User Story 4 - Group managers record in-person briefings (Priority: P2)

A group manager (for example a charge nurse) opens the request, chooses **Record in person**, ticks the attendees from their group's members in the audience, and saves. Alternatively they upload a sign-in sheet (CSV with an `email` column and optional `date`, up to 2,000 rows). Each is recorded as "In person — recorded by <name>" with the briefing date (defaults to today).

**Why this priority**: Needed by Meridian-type customers but the feature is useful without it.

**Independent Test**: As a manager of a group in the audience, record three members; verify each shows method "in person" with the recorder's name; upload a sheet with one unknown email and verify it is reported back and skipped.

**Acceptance Scenarios**:

1. **Given** a manager of a group that is in the audience (or any group when the audience is Everyone), **When** they record attendees, **Then** only members of that group who are in the audience can be recorded.
2. **Given** a user who manages no group in the audience, **When** they try to record, **Then** it is refused.
3. **Given** a CSV with rows that match no workspace user or are not in that group's audience, **When** imported, **Then** matching rows are recorded and the others are listed back with the reason and skipped.
4. **Given** a sheet with more than 2,000 rows, **When** uploaded, **Then** it is rejected with a clear message and nothing is recorded.
5. **Given** a person who already confirmed this round, **When** an in-person record covers them, **Then** nothing duplicates and they are reported as already confirmed.
6. **Given** a group manager who is not an owner or admin, **When** they record, **Then** they do not gain access to the Report, IP addresses or other people's statuses beyond what recording requires.

---

### User Story 5 - Keep the audience right as things change (Priority: P2)

Groups in the audience stay current: people who join while the request is open are added, get view access if needed and receive the first email; people who leave stay in the audience if they already confirmed (and otherwise drop out). Owners can edit the audience and due date, and **Ask everyone again** to start a new round. Ordinary edits to the document do not reset anyone.

**Why this priority**: Keeps long-running requests correct and low-noise (G5) but not required for a first useful release.

**Independent Test**: Add a user to an audience group mid-request and verify banner, access and email; edit the document and verify nobody is reset; ask again and verify everyone is outstanding with earlier responses preserved.

**Acceptance Scenarios**:

1. **Given** an open request to a group, **When** a user joins the group, **Then** they join the audience, gain view access if needed, and get the first email.
2. **Given** a user who leaves the group having not confirmed, **When** the change happens, **Then** they leave the audience and stop receiving reminders; if they had confirmed they stay with their response.
3. **Given** an open request, **When** the document is edited, **Then** no one's status or response changes and no new emails are sent.
4. **Given** an open request, **When** an owner chooses Ask everyone again, **Then** a new round begins, everyone in the audience is outstanding and gets a new email, and earlier-round responses remain visible under "Earlier rounds".
5. **Given** a closed request, **When** an owner tries to change the audience, ask again or nudge, **Then** it is refused.
6. **Given** an owner removes a person from the audience, **When** the change is saved, **Then** the person stops seeing the banner and receiving reminders and any responses they gave are retained.

---

### User Story 6 - Reminders and closing (Priority: P2)

Outstanding people get reminders 3 days before the due date, on the due date, and weekly afterwards, never more than one per person per day per request, and none once they confirm. A request closes automatically 30 days after the due date, or when an owner closes it. A closed request keeps its report and export but banners and reminders stop.

**Why this priority**: Drives completion, but depends on stories 1–2.

**Independent Test**: Advance time across the reminder points and verify each outstanding person receives exactly one reminder per slot, none after confirming, and the request closes at the right time.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** each reminder point passes, **Then** exactly one reminder is sent, even if the scheduled process runs more than once.
2. **Given** a person who confirms, **When** the next reminder point passes, **Then** nothing is sent to them.
3. **Given** the due date is changed, **When** reminder points are recalculated, **Then** points already passed are not resent.
4. **Given** the workspace preference is turned off, **When** reminder points pass, **Then** nothing is sent, and when it is turned back on, requests resume without a flood of missed reminders (at most one catch-up reminder per person).
5. **Given** a covered document that is archived or deleted while the request is open, **When** this happens, **Then** the request closes and its records are retained.

---

### User Story 7 - Withdraw a request started by mistake (Priority: P3)

An owner withdraws a request sent in error (wrong audience or due date). People no longer see a banner, To confirm entry, reminders or Report rows for it, and the view access that the request itself granted is removed (access people already had is untouched). Because acknowledgements are evidence, the confirmations already given are not destroyed: they are kept, marked as belonging to a withdrawn request, and remain available to workspace admins and in the audit log for the retention period.

**Why this priority**: Important for recovering from mistakes, but rare.

**Independent Test**: Start a request to Everyone, let someone confirm, withdraw, and verify no banners or report rows remain, the access grants created by the request are gone, pre-existing access remains, and an admin can still retrieve the confirmation.

**Acceptance Scenarios**:

1. **Given** an open or closed request, **When** an owner or admin withdraws it, **Then** it disappears from banners, To confirm lists, reminders and the document's Report tab.
2. **Given** view access that exists only because of the request, **When** it is withdrawn, **Then** that access is revoked; access that existed before or was granted by other means remains.
3. **Given** confirmations on the withdrawn request, **When** withdrawal completes, **Then** they remain stored and retrievable by workspace admins for seven years.
4. **Given** a withdrawn request, **When** a previously issued email link is opened, **Then** nothing is recorded.
5. **Given** withdrawal, **When** it completes, **Then** an audit event records who withdrew it and when.

---

### User Story 8 - Administration, plans and automation access (Priority: P3)

Workspace admins can switch the feature off in workspace settings (hides banners, stops reminders and email confirmations, keeps all data) and see all requests and reports. The feature is available on Business and Enterprise plans, and in every edition when self-hosted, with a staged-rollout switch for the hosted service. Automation clients can list requests, fetch one and confirm on the signed-in user's behalf, with the same rules as the app.

**Why this priority**: Required for rollout, not for the core value.

**Independent Test**: Turn the setting off, verify banners disappear and no emails go; turn on, verify they return with data intact.

**Acceptance Scenarios**:

1. **Given** the preference is off, **When** anyone opens a covered document, **Then** no banner appears and no confirmation can be recorded by any path, while existing data is untouched.
2. **Given** a plan without the feature on the hosted service, **When** an owner opens the menu, **Then** the option is unavailable.
3. **Given** an automation client, **When** it lists or fetches requests, **Then** it sees only what the signed-in user could see in the app, and confirming through it applies the same audience, round and duplicate rules.

---

### Edge Cases

- Audience resolves to more than 10,000 people: the request is refused before sending, with the count shown.
- Audience resolves to zero people (for example an empty group): sending is refused.
- Due date in the past or invalid: refused; changing the due date to the past is refused.
- A person is in the audience via several sources (user, group, Everyone): counted and emailed once.
- Everyone excludes suspended users and includes members, viewers and guests; people who join the workspace after Everyone was chosen are added to the audience.
- A guest or viewer asked to confirm a nested document they lack access to: access to every covered nested document is granted at the same time, including nested documents added to the pack later.
- A covered nested document is moved out of the pack, deleted or archived: it stops counting towards pack progress; responses are retained.
- Typed-name requirement changed mid-request: applies only to confirmations made after the change.
- The document is edited between a person opening and confirming: the confirmation records the version that was current at the moment of confirming.
- A forwarded email: anyone holding the link can confirm for the original recipient; the page makes clear who is being confirmed and the device is recorded.
- The same person confirms simultaneously in the app and by email: exactly one response is recorded.
- Email delivery bounces or an address is invalid: the person still sees the banner and To confirm entry; the report is unaffected.
- A recipient's notification settings turn off in-app or chat delivery: the email is still sent.
- A user suspended after confirming: confirmation retained and shown as "Left the workspace".
- Time zones: due dates are shown in each viewer's own time zone; reminder timing uses the workspace's default time zone.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: System MUST let users who can edit a published, non-archived document (and workspace admins) start an acknowledgement request on it. Drafts, templates and public share views MUST NOT have requests.
- **FR-002**: A document MUST have at most one open request; closed requests MUST remain listed in the document's report history.
- **FR-003**: The audience MUST support any mix of individual users, groups and Everyone, capped at 10,000 people per request; each person counts once.
- **FR-004**: Audiences defined by groups or Everyone MUST stay current while the request is open: new members are added and notified; members who leave without confirming are removed; those who confirmed remain.
- **FR-005**: When a person is added to the audience, System MUST grant view access to any covered document they cannot already open, including later additions and all nested documents of a pack, before notifying them. The sending dialog MUST disclose that access will be granted.
- **FR-006**: Owners MUST be able to change audience, due date and message of an open request, ask everyone again, close, and withdraw it.
- **FR-007**: Starting or changing a request MUST be refused when the audience is empty, over the limit, or the due date is in the past.

**Confirming**

- **FR-008**: Audience members MUST see a banner on every covered document and a To confirm entry until they confirm; the banner shows the owner's message and due date, and progress.
- **FR-009**: Confirming in the app MUST record the person, method "app", time, typed name when required, IP address, browser, and the document version current at that moment.
- **FR-010**: The email Acknowledge link MUST work without a session, be specific to one person and one request, be impossible to guess or alter, work only while the request is open, the feature is enabled and the person is still active, and record a confirmation (method "email") only after an explicit confirm action, never on merely loading the link.
- **FR-011**: The email confirmation page MUST show the person's name, the policy text read-only, require a typed name when the request does, and expose only the covered documents of that request.
- **FR-012**: A person MUST be able to confirm each covered document once per round; repeats MUST be no-ops returning the existing response. Concurrent confirmations MUST yield exactly one response.
- **FR-013**: For packs, banners MUST show "N of M documents confirmed" with a link to the next unconfirmed document; a person's overall status is Confirmed only when every covered document is confirmed, and the report shows per-document detail.
- **FR-014**: Confirmations MUST NOT be possible on behalf of someone else through the app; each person confirms only for themselves.

**In-person briefings**

- **FR-015**: Group managers MUST be able to record in-person confirmations only for members of a group they manage that is part of the audience (any group when the audience is Everyone), by ticking people or uploading a CSV of up to 2,000 rows.
- **FR-016**: Rows that match no workspace user, or a user not in the audience for that group, MUST be reported back with the reason and skipped.
- **FR-017**: In-person records MUST store the recorder and briefing date (default today) and be displayed as "In person — recorded by <name>".

**Changes and rounds**

- **FR-018**: Ask everyone again MUST start a new round, keep earlier responses, make everyone outstanding and send the first email again.
- **FR-019**: Edits to a covered document during an open request MUST NOT start a round, alter responses or trigger emails.

**Reminders and closing**

- **FR-020**: System MUST send reminders to outstanding people 3 days before the due date, on the due date, and weekly afterwards, at most once per person per day per request, exactly once per reminder point, restarting for each round.
- **FR-021**: Requests MUST close automatically 30 days after the due date or on owner action; closing stops banners and reminders and keeps report and export.
- **FR-022**: Archiving or deleting a covered document MUST close the request while retaining its records.

**Reporting and export**

- **FR-023**: Owners and workspace admins MUST see a Report tab listing every audience member with status (Confirmed, Outstanding, Overdue after due date, Left the workspace), time, method, recorded by, typed name, IP address and browser, for the current round plus collapsed earlier rounds, filterable by status, group and method.
- **FR-024**: Everyone else who can read the document MUST see only their own status and aggregate progress; per-person data and device details MUST NOT be disclosed to them through any screen, live update or automation interface.
- **FR-025**: Progress (for example "212 of 260 confirmed") MUST show on the banner and Report and update live.
- **FR-026**: Owners MUST be able to nudge outstanding people, subject to the daily limit.
- **FR-027**: Export evidence MUST run in the background and email the requesting owner a download link, producing a ZIP with a spreadsheet-readable list (including round and document version acknowledged, headed with document title and last-updated date) and a PDF of the document as it reads at export time. Exported cells MUST be protected against spreadsheet formula injection. Only owners and admins can export.
- **FR-028**: Suspended and deleted users MUST show as "Left the workspace", leave the outstanding count, and keep their responses.

**Retention and integrity**

- **FR-029**: Confirmation records MUST be immutable: no user, including admins, can edit or delete an individual confirmation.
- **FR-030**: Confirmation records MUST be kept seven years, surviving archiving or deletion of the document, withdrawal of the request, and departure of the person.
- **FR-031**: Withdrawing MUST remove the request from all user-facing surfaces and revoke only the view access the request created, while retaining confirmations per FR-030, retrievable by workspace admins.

**Notifications**

- **FR-032**: Request and reminder emails MUST always go to outstanding audience members regardless of notification settings, with subject "Please confirm: <title> (due <date>)" and body containing the owner's message, due date, first 600 characters of the policy, Open policy and Acknowledge.
- **FR-033**: A request notification MUST also appear in the in-app inbox and chat channels, honouring each user's notification settings for those channels.

**Administration**

- **FR-034**: Workspace admins MUST be able to turn the feature off for the workspace (default on); when off, banners, reminders, email confirmation and new confirmations stop while all data is kept.
- **FR-035**: The feature MUST be available on Business and Enterprise on the hosted service and in all self-hosted editions, with a deployment switch for staged rollout.
- **FR-036**: Authorized automation clients MUST be able to list requests, fetch a request, and confirm as the signed-in user, under the same permissions and rules as the app.
- **FR-037**: System MUST record audit events (visible to admins) for create, update, confirm (with method), record in person, ask again, close, withdraw and export.

### Key Entities

- **Acknowledgement Request**: An owner's ask on one document (optionally with nested documents): audience definition, message, due date, typed-name requirement, current round, status (open, closed, withdrawn), creator.
- **Audience Member**: A person in a request's audience, with how they got there (individual, group, Everyone), when added, and which group.
- **Response (Acknowledgement)**: Immutable record that one person confirmed one covered document in one round: method (app, email, in person), time, typed name, recorder, briefing date, IP address, browser, the document version acknowledged.
- **Round**: A numbered cycle within a request; status is computed per round.
- **Access Grant**: View access created by a request, distinguishable from pre-existing access so withdrawal can revoke only what it added.
- **Evidence Export**: A background-produced ZIP delivered to the owner.
- **Reminder Slot**: A scheduled reminder point per request, round and person, sent at most once.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A signed-out person on a phone can go from opening the email to a recorded confirmation in under 60 seconds in at least 95% of timed trials.
- **SC-002**: A policy owner with no admin role can start a request to an audience of 500 in under 3 minutes.
- **SC-003**: In frontline-heavy workspaces, at least 40% of confirmations come from email.
- **SC-004**: For a request audience of 10,000, progress and report views stay usable (first screen shown within 3 seconds) and live progress reaches viewers within 5 seconds of a confirmation.
- **SC-005**: Zero cases in testing where a non-owner can see another person's status, IP address or browser.
- **SC-006**: Zero duplicate confirmations or duplicate reminders under repeated or simultaneous actions in testing.
- **SC-007**: An auditor can match every exported row to the document text and version without extra manual work; the design partner auditor at Tallis accepts the export without rework.
- **SC-008**: 100% of recorded confirmations remain retrievable after the document is deleted, the person is deleted, or the request is withdrawn.
- **SC-009**: Median time to 90% confirmed is tracked per request, along with exports per closed request and reminder emails per confirmation.
- **SC-010**: Three of four design partners run their annual policy cycle with the feature and no P1 bugs are open at general availability.

## Assumptions

- Open questions in the PRD are resolved for this release: a policy pack is "confirmed" only when all documents are confirmed, with per-document detail in the report; email excerpts are not localized; quizzes, a "re-ask only older confirmations" option and Microsoft Teams reminders are out of scope.
- Withdrawal conflicts in the PRD (deleting responses vs. immutable seven-year evidence) are resolved in favour of retention: withdrawn requests are hidden and no longer counted, but their confirmations are retained and admin-retrievable.
- Because mail scanners load links automatically, loading the email link does not itself confirm; one extra explicit tap is required on the page, still without sign-in. This deliberately refines the PRD's "opening the link records a response".
- Anyone holding a forwarded email can confirm for the original recipient; this is accepted for frontline shared-mailbox use, mitigated by showing the person's name, recording device details and honouring the typed-name option. Preventing it entirely would require sign-in, contrary to the goals.
- Email links in packs confirm only documents the person explicitly confirms.
- Confirming through an automation client uses the signed-in user's own credentials, is recorded as method "app", and agents should only confirm on explicit user instruction.
- Granting view access to Everyone (including guests) on a document is an intended, disclosed side effect of requesting acknowledgement.
- Retention beyond workspace deletion follows the platform's existing deletion policy; seven years applies while the workspace exists.
- In-person records contain no device details of the attendee; mistaken in-person records cannot be edited or deleted (immutable); owners can ask everyone again or withdraw instead.
- Audience members added after the due date still get an immediate first email; reminders follow the remaining slots.
- Nudge counts toward the one-reminder-per-person-per-day limit.
- The existing document-to-PDF and file-export capabilities, group-manager roles, notification inbox and audit log are reused; no data migration of existing data is needed.
- Dates and times are stored in UTC and displayed in the viewer's time zone.
