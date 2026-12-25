# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Time Tracking — Worklogs, Timesheets & Billable Reports' (Plane, Cloud beta 2027-02-22, GA 2027-04-12, self-managed 1.14)."

## User Scenarios & Testing *(mandatory)*

Roles used below follow the PRD: **member** (workspace member, project member or admin), **guest** (workspace or project guest, including client staff and contractors), **project lead** (the project's lead), **billing manager** (a workspace member flagged by an admin), and **workspace admin**.

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest who works on a work item in a project with time tracking enabled logs time against it, either with a running timer or by entering a duration. The work item's **Time** tab shows everything logged so far, so the person and their project lead can see where time went.

**Why this priority**: This is the core value of the feature. Every other flow (timesheets, approvals, billing) depends on time being recorded against work items. It also delivers value on its own: a person can log time and see the total on the work item.

**Independent Test**: Enable time tracking on a project, open one of its work items, start a timer, stop it, and confirm a time entry appears in the Time tab with the correct duration. Then log a second entry manually and confirm the totals bar updates.

**Acceptance Scenarios**:

1. **Given** a project with time tracking enabled and a member assigned to a work item, **When** the member starts the timer from the work-item header, works for a while, and stops it, **Then** a form opens with the measured duration (editable), an empty description field, and a Billable switch whose default comes from the project's "Billable by default" setting, and saving it creates one time entry on that work item.
2. **Given** a running timer on work item A, **When** the same person starts a timer on work item B, **Then** the timer on A stops and its time is saved, and only the timer on B is running.
3. **Given** a work item open in the Time tab, **When** a person clicks **Log time** and enters `1h 30m`, `1.5` or `90m` with a date, **Then** an entry of 90 minutes on that date is created and appears at the top of the list (newest first).
4. **Given** a person with a timer running in a browser tab, **When** the person looks at the workspace header, **Then** it shows the work-item identifier and the elapsed time (for example "KF-142 · 00:14:32"), and the same timer is visible from another device signed in as the same person.
5. **Given** a work item with several entries, **When** the Time tab is opened by a member, **Then** the totals bar shows logged time, the estimate (only if the project uses estimates) and remaining time, and each entry shows the person, date, duration, description and billable state, but no money amounts.
6. **Given** a billing manager opens the same Time tab, **When** it loads, **Then** each entry also shows its value (duration × that person's bill rate for that date) and the totals bar shows the value total.
7. **Given** a work item whose project has time tracking disabled, **When** anyone tries to log time on it through the UI or the external API, **Then** the attempt is refused with a clear "time tracking is disabled for this project" message and nothing is saved.
8. **Given** an external desktop timer that uses the public API with a valid personal credential, **When** it creates, edits or deletes an entry, **Then** the same rules as the UI apply (ownership, timesheet lock, project setting).

---

### User Story 2 - Fill in a weekly timesheet across all projects (Priority: P1)

A person opens **My timesheet** for the current week and sees one grid covering all their projects: rows are work items, columns are Monday to Sunday, and cells are hours. They add rows from their recent work items or by pasting a work-item link, type hours into cells, and every entry created in the grid is saved against the right work item and day.

**Why this priority**: The PRD's stated goal is logging time in under 10 seconds from anywhere, and a single weekly grid is how most people fill in their week. Without it, time is logged one work item at a time and the weekly approval has nothing to approve.

**Independent Test**: Open the timesheet for the current week, add a row by pasting a work-item link from another project, type 2 hours on Tuesday, reload the page, and confirm the row and cell persist and that the entry appears in that work item's Time tab.

**Acceptance Scenarios**:

1. **Given** a person opens **My timesheet** on a Monday, **When** the page loads, **Then** the current ISO week (Monday to Sunday, in the person's timezone) is shown with an empty week, and a timesheet exists for that week once the person has opened it.
2. **Given** a person has logged time on work items in the last 30 days or was assigned, created, or commented on them in that period, **When** they type in the **Add row** search, **Then** matching recent work items are offered as results.
3. **Given** a person pastes a full work-item link (for example `https://app.plane.so/kestrel/browse/KF-142/`), an identifier (`KF-142`), or a work-item ID, **When** they confirm the add, **Then** the row is added showing the work item's identifier, title, state, priority and project, exactly as the peek overview header shows them.
4. **Given** a pasted reference that does not resolve to a work item the person can see, **When** they try to add it, **Then** the row is not added and the person sees "Work item not found or not accessible".
5. **Given** a row for work item KF-142, **When** the person types `2` in the Tuesday cell and leaves the cell, **Then** a time entry of 120 minutes on KF-142 for that Tuesday exists, and the cell shows `2:00`.
6. **Given** a cell already contains a timer or manual entry for the same work item and day, **When** the person types a new total, **Then** the cell shows the typed total and the difference is recorded as a timesheet entry; if the typed total is lower than the timer and manual entries already recorded for that cell, the change is refused with an explanation and the cell is unchanged.
7. **Given** a person adds a row and enters no hours, **When** they reload the page, **Then** the row is still there for the week.
8. **Given** the week contains a timesheet entry or a calendar-converted entry, **When** the person views the grid, **Then** those entries appear in the same cells as timer and manual entries.
9. **Given** a person needs to load a week of time from another tool, **When** they import a CSV file for that week, **Then** each row's work-item reference is resolved the same way as a pasted link, and rows that cannot be resolved are reported back individually without blocking the rest of the file.

---

### User Story 3 - Submit a week, have the right lead approve it, and lock approved time (Priority: P1)

A person submits their week when it is complete. Plane shows them who the week will go to before they submit, and notifies that approver. The approver reviews the week, can comment, rejects it with a reason, or approves it. Approved weeks and their entries are locked for everyone except a workspace admin, who can reopen them.

**Why this priority**: The PRD makes approved time the single source of truth for billing and payouts. Without approval and locking, no number is trustworthy enough to invoice or pay from.

**Independent Test**: As a member, log time across two projects in one week and submit it. Confirm the displayed approver is the lead of the project with the most minutes. As that lead, approve the week. Confirm that the member can no longer change its entries and that a workspace admin can reopen it.

**Acceptance Scenarios**:

1. **Given** a person has logged time in two projects that week, **When** they open the submit dialog, **Then** the dialog names the approver ("Goes to: Ana Ruiz") determined by the rule in the Assumptions section (the lead of the project with the most minutes that week).
2. **Given** a timesheet with zero hours, **When** the person submits it, **Then** the submission is accepted (holiday week).
3. **Given** a submitted week, **When** the approver receives the notification, **Then** it arrives in-app and by email and links directly to the week in **Time → Approvals**.
4. **Given** a submitted week, **When** the author corrects an entry, adds an entry or moves time to another work item, **Then** the change is saved and appears in the week's activity, and the week stays `submitted`.
5. **Given** a submitted week in **Time → Approvals**, **When** the approver reads it, **Then** the card shows the person, total hours, billable hours, and the entries grouped by project, and the approver can add a comment.
6. **Given** a submitted week, **When** the approver clicks **Reject** without a reason, **Then** the reject action is blocked until a reason is entered; with a reason, the week returns to `draft`, the author is notified with the reason, and the author can edit and submit again.
7. **Given** several submitted weeks in the approvals list, **When** the approver selects them and clicks **Approve selected**, **Then** each selected week is approved; if one fails, the others still complete and the failure is shown for that week only.
8. **Given** an approved week, **When** anyone (including the author and the approver) tries to add, edit or delete an entry in it, **Then** the change is refused and the week's status is shown as approved.
9. **Given** an approved week, **When** a workspace admin clicks **Reopen**, **Then** the week returns to `submitted` and its entries become editable again, provided it is not included in a billing or payout export that has been marked as sent.
10. **Given** an approved week that is part of an export marked as sent, **When** a workspace admin tries to reopen it, **Then** the reopen is refused and the message names the export.
11. **Given** a submitted week, **When** a person who is neither its approver nor a workspace admin tries to approve or reject it, **Then** the action is refused.

---

### User Story 4 - Turn calendar meetings into timesheet suggestions (Priority: P2)

A person connects their calendar by pasting its secret ICS (iCal) address. Meetings from the visible week appear in their timesheet as suggestions. If the event names a work item, the suggestion is pre-filled. One click turns a suggestion into a time entry. If the calendar can't be read, the panel explains why so the person can fix it without contacting support.

**Why this priority**: Design partners said meetings are about half of their day and that calendar suggestions are what gets timesheets filled in. It is valuable but not required for logging and approval to work, so it follows them.

**Independent Test**: Paste a valid calendar feed address, confirm that a meeting in the current week appears as a suggestion, click it, and confirm a time entry is created with the meeting's duration. Then paste an invalid address and confirm the panel shows the HTTP status and the beginning of the response.

**Acceptance Scenarios**:

1. **Given** a person pastes a valid calendar feed address in **My timesheet → Calendar**, **When** the first read succeeds, **Then** the panel shows the last sync time and the events of the current and previous week appear as grey suggestion chips in their day columns.
2. **Given** an event title or description contains a work-item identifier such as `KF-142`, **When** the suggestion appears, **Then** it is pre-filled with that work item; otherwise the person must choose one before converting it.
3. **Given** a suggestion, **When** the person clicks it and confirms, **Then** a time entry with the event's duration on the event's day is created with source "calendar", and the suggestion no longer appears as open.
4. **Given** an all-day event or an event marked as "free", **When** the suggestions are generated, **Then** that event does not appear as a suggestion.
5. **Given** the calendar feed address has expired and returns a sign-in page, **When** the read fails, **Then** the panel shows the HTTP status (or error name) and the first 2 KB of what the server returned, so the person can tell it is a login page.
6. **Given** a feed has failed 10 times in a row, **When** the tenth failure happens, **Then** the feed is paused and the person is notified; pressing **Sync now** resumes it.
7. **Given** a person presses **Sync now** twice within a minute, **When** the second press happens, **Then** no second read is started and the panel says when the next sync is allowed.
8. **Given** a calendar feed is connected, **When** the person has opened the timesheet in the last 7 days, **Then** the feed is read at least every 15 minutes.
9. **Given** the person clicks **Disconnect**, **When** it completes, **Then** the stored feed address and all unconverted suggestions are removed, while converted time entries stay.
10. **Given** a feed address that is on an internal network and not allowed by the workspace, **When** a read is attempted, **Then** the read is refused and the panel says the address is not permitted; if the workspace has listed that host or address range, the read proceeds.
11. **Given** a person views the calendar panel, **When** they look at the stored address, **Then** only the host name is shown; the full address is never displayed again after it is saved.

---

### User Story 5 - Maintain rates and keep them private (Priority: P2)

Billing managers and workspace admins keep a rate card: a default bill rate and cost rate per person, optional per-project bill-rate overrides, each with an effective-from date. Everyone else works in hours only. Cost and value figures appear only where a billing manager or workspace admin is looking.

**Why this priority**: Rates are needed before value, cost and margin can be shown, and the privacy rule is a stated goal of the feature (Petrel Health: "Only finance should see what people cost"). It is needed before billing and payout exports, but not before logging and approval.

**Independent Test**: As a billing manager, set a bill rate and a cost rate for a member effective from a past date. Log time, then confirm the billing manager sees the value on entries while a plain member viewing the same work item sees hours only and cannot reach the rate card.

**Acceptance Scenarios**:

1. **Given** a billing manager opens **Settings → Billing rates**, **When** they add a default bill rate and cost rate for a member with an effective-from date, **Then** the rate is saved and entries dated on or after that date use it.
2. **Given** a member has two rates (one effective from January 1 and one from March 1), **When** an entry dated February 15 is valued, **Then** the January rate is used.
3. **Given** a project-specific bill-rate override exists for a member, **When** an entry on that project is valued, **Then** the override is used instead of the default bill rate.
4. **Given** a member or guest, **When** they open **Settings** or make a direct request for the rate card, **Then** the rate card is not shown and the request is refused.
5. **Given** a member or guest, **When** they view any work item's Time tab, timesheet or report, **Then** no bill rate, cost rate, value, cost or margin figure appears anywhere.
6. **Given** a workspace admin changes a member's billing-manager flag in **Settings → Members**, **When** the change is saved, **Then** that person immediately gains or loses access to rates, cost and value figures.

---

### User Story 6 - Reports that everyone looks at the same way (Priority: P2)

Leads and finance open built-in reports (Utilization by person, Hours by project, Profitability by project) or build custom reports by date range, grouping and filters. Saved reports appear in the sidebar for the whole workspace, and sharing a link shows the same numbers to everyone. The Monday review should open instantly for dozens of people at once.

**Why this priority**: Reports answer "where did our time go" and "are we making money on this client", which drive the adoption case. They depend on time entries, approvals and rates, so they come after those.

**Independent Test**: Log time across two projects for three people, approve one week, then open the Utilization report, save it with a name, and open the saved link as a different member. Confirm both see the same hours and that the Value/Cost columns are absent for the member.

**Acceptance Scenarios**:

1. **Given** a workspace with time entries, **When** a member opens **Time → Reports**, **Then** the three built-in reports are available and the columns are Hours, Billable hours and Approved hours.
2. **Given** a billing manager or workspace admin opens the same report, **When** it loads, **Then** it also shows Value, Cost and Margin columns.
3. **Given** a person chooses a date range, a grouping (project, person, client, week or label) and filters (project, person, billable, approval status), **When** they run the report, **Then** the results match the filters.
4. **Given** a report, **When** the person saves it with a name, **Then** it appears in the sidebar for every workspace member, and the report link (`/{workspace}/time/reports/{report-id}`) opens the same saved report.
5. **Given** a report viewed by a person, **When** the person is a member or guest, **Then** only projects they belong to are included in the figures, and a total for the workspace is not shown to them.
6. **Given** sixty people open the same saved report within a few minutes on a workspace with 1.1 million entries, **When** each one opens it, **Then** each sees identical figures and each page opens within the response-time target in the Success Criteria.
7. **Given** time entries change after a report result has been produced, **When** someone opens the report within 10 minutes, **Then** the report may still show the earlier figures; after 10 minutes it reflects the change.
8. **Given** a person clicks **Share**, **When** the link is copied, **Then** opening it shows the same saved report with the same figures for anyone with workspace access.

---

### User Story 7 - Billing and payout exports from approved time (Priority: P3)

Billing managers and workspace admins export approved billable time per client or project and month for invoicing (date, person, work item, description, hours, bill rate, amount; CSV or Xero-ready CSV), and approved hours per contractor for a month with their cost rate for payouts. An export can be marked as sent, which then protects the weeks it contains from reopening.

**Why this priority**: Exports are the main way finance uses the data, but they are built from approved time and rates, which must exist first. Most design partners need them for their first month-end, so they are in v1.

**Independent Test**: Approve two weeks containing billable time for one client, one of them with an unapproved week also present. Run a billing export for that client and month. Confirm the file contains only the approved billable entries with the correct amounts, then mark it as sent and confirm one of its weeks can no longer be reopened.

**Acceptance Scenarios**:

1. **Given** approved and unapproved billable entries for a client in a month, **When** a billing manager runs a billing export for that client and month, **Then** the file contains only approved billable entries, with date, person, work item, description, hours, bill rate and amount.
2. **Given** a billing export is requested, **When** the person chooses CSV or Xero-ready CSV, **Then** the file is produced in the chosen format.
3. **Given** approved hours for several contractors in a month, **When** a billing manager runs a payout export, **Then** the file lists approved hours per contractor multiplied by their cost rate for that month.
4. **Given** a payout covers people in more than one currency, **When** the export is produced, **Then** there is one file per currency.
5. **Given** an export is produced, **When** it completes, **Then** the person who ran it is recorded, the file is available by a link delivered to them by email, and the link expires.
6. **Given** a billing manager or workspace admin marks an export as sent, **When** it is saved, **Then** the export shows the time it was marked, and the weeks it contains cannot be reopened.
7. **Given** a member or guest, **When** they try to start or view an export, **Then** the request is refused.

---

### Edge Cases

- What happens when a person's running timer is stopped from another device? The timer stops and its time is saved once; the first stop wins and the second request reports that no timer is running.
- What happens when a timer runs past midnight or across a week boundary? The entry is dated by its start time, and the duration is split at midnight into entries on each day, so no week is changed by a timer that is still running at its end.
- What happens if a duration is entered as zero, negative, or above 24 hours in a single entry? It is refused; a single entry must be between 1 and 1,440 minutes.
- What happens if a work item is closed or archived after time was logged? Its time stays visible and can still be logged and edited until the week is approved.
- What happens to unapproved time when a work item is deleted? The unapproved entries are removed with it, after a confirmation that names the number of hours removed. Approved time blocks the deletion with a message that points to the approved time.
- What happens when a person is removed from a project or the workspace after logging time? Their approved time remains in reports and exports. Their unapproved time stays on the project, and project admins can still correct it; the former member can no longer edit it.
- What happens when a project's lead changes after a week was submitted? The approver stays as stored on the week until it is rejected and submitted again.
- What happens when a project has no lead and the workspace has no default approver? Every workspace admin sees the week in **Time → Approvals**.
- What happens when two people both log time against the same work item on the same day? Both entries are kept and appear separately; totals are the sum.
- What happens when a pasted link belongs to a different workspace? It is treated as not found.
- What happens when a calendar event recurs? Each occurrence is a separate suggestion; converting one does not affect the others.
- What happens when a calendar event is changed or cancelled after its suggestion was created? The next successful read updates the suggestion; a cancelled event's suggestion is removed unless it was already converted.
- What happens when the calendar server returns a very large response? The read is stopped at 5 MB and reported as a failed read with the first 2 KB shown.
- What happens when the calendar host redirects several times? Redirects are followed up to 5 times; more than that is reported as a failed read.
- What happens when a person's timezone changes mid-week? The week boundary uses the timezone in effect when the week is opened; entries keep the date they were logged on.
- What happens when a rate has no effective date that covers an entry's date? The entry is valued as zero and flagged as "no rate" for billing managers; it still counts in hours and is still exported with an empty rate.
- What happens when a billing export is requested for a month that still has unapproved weeks? The export contains only approved time, and the export summary shows how many submitted or draft weeks were excluded.
- What happens when a guest's access to a project is removed? Their logged time on that project is kept, and they can no longer see or log time there.
- What happens when a person tries to submit a week while a reject is pending? A week cannot be submitted while it is already `submitted` or `approved`.

## Requirements *(mandatory)*

### Functional Requirements

**Logging time**

- **FR-001**: System MUST let a person log time against a work item as a time entry with: work item, person, date, duration in whole minutes (1 to 1,440), optional description (up to 2,000 characters), billable flag, and source (timer, manual, timesheet, calendar or api).
- **FR-002**: System MUST allow a person to have only one running timer at a time; starting a timer on another work item MUST stop and save the running one.
- **FR-003**: System MUST allow time to be logged only on work items in projects with time tracking enabled, and MUST refuse otherwise with a message stating that time tracking is disabled for the project.
- **FR-004**: System MUST allow archived and closed work items to receive time.
- **FR-005**: Members and guests MUST be able to log time only as themselves, on projects they belong to.
- **FR-006**: Project admins MUST be able to log, edit and delete time for anyone in their project.
- **FR-007**: A person MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-008**: System MUST show a Time tab on every work item that anyone who can open the work item can see; the tab shows a totals bar (logged, estimate if the project uses estimates, remaining) and a list of entries newest first.
- **FR-009**: Entries MUST default their billable flag from the project's "Billable by default" setting.
- **FR-010**: System MUST accept durations typed as `1h 30m`, `1.5` (hours), or `90m`, and MUST show the saved duration in the same format.
- **FR-011**: System MUST expose the same logging, editing and deletion rules through the external API, so that desktop timers can log time.

**Timesheets**

- **FR-012**: System MUST provide one timesheet per person per ISO week (Monday to Sunday in the person's timezone), created when the person first saves an entry or first opens that week.
- **FR-013**: The timesheet MUST list every work item the person logged time on during the week, plus rows they added, across all projects.
- **FR-014**: Adding a row MUST accept a work-item link, a work-item identifier (for example `PROJ-123`) or a work-item ID; the row MUST show identifier, title, state, priority and project, and the resolution MUST be the same in the grid, the external API and the CSV import.
- **FR-015**: Rows MUST persist for the week even when they have no hours.
- **FR-016**: Typing a value in a cell MUST set the total for that work item and day, recording the difference as a timesheet entry, or refuse the change with an explanation when the value is lower than timer and manual entries already in the cell.
- **FR-017**: Entries created by timers, manual entry, calendar conversion, the API and the timesheet MUST all appear in the same cells.
- **FR-018**: System MUST allow a person to import a week of time from a CSV file, resolving work-item references as in FR-014 and reporting unresolved rows individually.
- **FR-019**: System MUST show each person's timesheet as "My timesheet" for the current week by default, with the ability to move to other weeks.
- **FR-020**: Work-item search for adding rows MUST offer work items that the person was assigned, created, commented on or logged time on in the last 30 days.

**Calendar suggestions**

- **FR-021**: Each person MUST be able to connect at most one calendar feed per workspace by entering its secret ICS address; the address MUST be stored encrypted and MUST never be shown again in full, only its host.
- **FR-022**: The calendar feed MUST be read at least every 15 minutes while the person has opened their timesheet in the last 7 days, and on **Sync now**, which MUST be limited to once per minute.
- **FR-023**: Suggestions MUST be produced for events in the current and previous week; all-day events and events marked as free MUST be ignored.
- **FR-024**: If an event names a work item (identifier in title or description), its suggestion MUST be pre-filled with that work item.
- **FR-025**: The calendar panel MUST show the last successful sync time, and, if the last read failed, the status (HTTP status or error name) and the first 2 KB of the response.
- **FR-026**: After 10 consecutive failed reads the feed MUST be paused and the person notified; **Sync now** MUST resume it.
- **FR-027**: Disconnecting MUST remove the stored address and all unconverted suggestions, and MUST leave converted entries in place.
- **FR-028**: Calendar reads MUST NOT be allowed to reach internal or private network addresses unless the workspace has explicitly listed the host or address range in its calendar-server allowlist, and MUST follow up to 5 redirects and stop at 5 MB.
- **FR-029**: System MUST NOT write to calendars.

**Submit & approval**

- **FR-030**: A person MUST be able to submit their week for approval at any time, including with zero hours. Submitting moves the week to `submitted`.
- **FR-031**: The approver for a submitted week MUST be determined as described in the Assumptions, and MUST be shown to the person before submission ("Goes to: [name]").
- **FR-032**: Submitting MUST notify the approver in-app and by email.
- **FR-033**: While a week is submitted, its author MUST be able to keep editing entries; every change MUST appear in the week's activity.
- **FR-034**: Approvers MUST see a queue of submitted weeks in **Time → Approvals**, with each week's person, total hours, billable hours and entries grouped by project, and MUST be able to comment.
- **FR-035**: Approve and Reject MUST be available only to the week's approver and to workspace admins. Reject MUST require a reason; a rejected week returns to `draft`, and the author is notified with the reason.
- **FR-036**: Approve selected MUST approve each selected week separately, and a failure on one week MUST NOT stop the others.
- **FR-037**: Approving MUST set the week and all its entries to approved and MUST record who approved and when.
- **FR-038**: Approved weeks and their entries MUST be locked: no entry may be added, edited, deleted or moved in an approved week by anyone.
- **FR-039**: Only workspace admins MUST be able to reopen an approved week, and only when it is not included in an export marked as sent.
- **FR-040**: Approved time MUST block deletion of the work item it belongs to, and the refusal MUST point to the approved time.

**Rates**

- **FR-041**: Billing managers and workspace admins MUST be able to maintain a rate card: a default bill rate and cost rate per person, optional per-project bill-rate overrides, each with an effective-from date and a currency.
- **FR-042**: An entry MUST be valued with the rate in effect on the entry's date; a project override takes precedence over the default bill rate.
- **FR-043**: The rate card MUST be visible and editable only by billing managers and workspace admins.
- **FR-044**: Bill rates, cost rates, values, costs and margins MUST be shown only to billing managers and workspace admins, in every screen, export and API response that could reveal them.
- **FR-045**: Billing managers MUST be granted or revoked per workspace member by workspace admins in **Settings → Members**.

**Reports & exports**

- **FR-046**: System MUST provide three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports with a date range, grouping (project, person, client, week or label) and filters (project, person, billable, approval status).
- **FR-047**: Reports MUST show Hours, Billable hours and Approved hours to all workspace members; Value (billable hours × bill rate) MUST be shown only to billing managers and workspace admins; Cost and Margin MUST be shown only to billing managers and workspace admins.
- **FR-048**: Reports MUST include only projects the viewer belongs to, except that workspace admins and billing managers see all projects.
- **FR-049**: A person MUST be able to save a report with a name; saved reports MUST be visible to all workspace members (within their project scope) and MUST be reachable from a stable link.
- **FR-050**: Reports MAY reflect time that is up to 10 minutes old; everyone opening the same saved report within that window MUST see identical figures. Exports MUST always read current data.
- **FR-051**: Billing exports MUST contain only approved billable entries for a chosen client or project and month, with date, person, work item, description, hours, bill rate and amount, in CSV or Xero-ready CSV.
- **FR-052**: Payout exports MUST contain approved hours per contractor for a chosen month multiplied by their cost rate, and MUST be produced as one file per currency.
- **FR-053**: Exports MUST be restricted to billing managers and workspace admins; each export MUST record who ran it and when, and the file MUST be delivered to that person by a time-limited link sent by email.
- **FR-054**: An export MUST be markable as sent, after which the weeks it contains MUST NOT be reopened.

**Activity & notifications**

- **FR-055**: Creating, editing and deleting time entries MUST appear in the work item's activity; submit, approve, reject and reopen MUST appear in the week's activity.
- **FR-056**: Submit, approve, reject and feed-paused events MUST notify the relevant person in-app and by email.

**Settings & availability**

- **FR-057**: Workspace admins MUST be able to set the workspace's default approver, turn calendar suggestions on or off for the workspace (default on), set rounding for entries to 1, 5, 6 or 15 minutes (default 1), and list calendar hosts or address ranges that are allowed on the internal network.
- **FR-058**: Project admins MUST be able to set the client name and "Billable by default" for their project, in addition to the existing time-tracking toggle.
- **FR-059**: The feature MUST be available only when the instance's time-tracking feature flag is on; when it is off, the time-tracking screens and time-entry API MUST NOT be offered.

### Key Entities

- **Time entry**: One block of time on a work item by one person on one date. Has a duration, description, billable flag, source, and the approval state of its week.
- **Timesheet**: One person's record for one week. Holds its status (draft, submitted, approved), approver, and approval or rejection details.
- **Timesheet row**: A work item the person has chosen to show in a week, kept even when it has no hours.
- **Running timer**: The single timer a person may have active, with its work item and start time.
- **Calendar feed**: A person's connection to a calendar, with the stored address (encrypted), host, last successful sync, last failure, and paused state.
- **Calendar suggestion**: A meeting from the feed that may be turned into a time entry; it may be linked to a work item and may have been converted.
- **Rate**: A bill rate and cost rate for a person (or a person on a project), in a currency, effective from a date.
- **Saved report**: A named report definition shared across the workspace.
- **Export**: A billing or payout file for a period, who created it, and when it was marked as sent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log a duration on a work item from its page in under 10 seconds, from opening the Time tab to seeing the entry in the list.
- **SC-002**: A person can add a row to their weekly timesheet by pasting a work-item link and see the row (identifier, title, state, priority, project) in under 2 seconds.
- **SC-003**: At least 70% of rows added to the timesheet in a pilot start from a pasted link or identifier.
- **SC-004**: Built-in and saved reports open in under 1.5 seconds at the 95th percentile for workspaces with up to 2 million time entries.
- **SC-005**: Sixty people opening the same saved report within a few minutes see identical figures on 100% of those views.
- **SC-006**: 100% of billing and payout export rows come from approved weeks; a test export of a mixed approved and unapproved month contains zero unapproved entries.
- **SC-007**: 0 bill rates, cost rates, values, costs or margins are visible to members or guests across the work-item Time tab, timesheet, reports, exports and API responses in a permissions review.
- **SC-008**: A calendar feed that cannot be read shows the status and response excerpt to the person on the calendar panel in 100% of failed reads.
- **SC-009**: A billing manager can approve 15 submitted weeks in one action in under 30 seconds.
- **SC-010**: Median time from submission to approval is under 24 hours in the design-partner beta.
- **SC-011**: On the Monday of a review, the median time to open a saved report is under 0.5 seconds, even with sixty people opening it within a few minutes.
- **SC-012**: In the first 30 days after general availability, at least 60% of time-tracking-enabled projects record at least one entry in a given week.

## Assumptions

The PRD left the following open. Each decision below is a reasonable default chosen so that the specification is complete; each can be revisited during planning.

**Conflicts resolved in favour of stated goals**

- **Rate privacy vs. per-entry value (PRD §5.1, §5.5, §7.2 vs. Goal 4 and FR-20).** The PRD asks for an entry-level "value" on the Time tab and in reports, but also says bill and cost rates and anything that reveals them are visible only to billing managers and workspace admins. Decision: value (and totals of value) is shown only to billing managers and workspace admins. Project leads see hours, not value, which means Kestrel's leads do not see live cost per work item; billing managers do. This is the single most consequential choice here and should be confirmed with the design partners.
- **"Editable" vs. "locked" weeks.** Submitted weeks stay editable by the author (PRD §5.4); approved weeks are locked (FR-038). Both are kept as written.

**Open questions from the PRD (decided here)**

- **Timer across browsers (PRD §12.1).** Yes: the running timer is held server-side, so it can be seen and stopped on any device signed in as the person. Conflicts are resolved by "first stop wins"; there is no extra conflict UX in v1.
- **Non-billable reason picklist (PRD §12.2).** Out of v1. The billable flag stays a plain yes/no.
- **Payout export currencies (PRD §12.3).** One file per currency (FR-052).
- **Week start (PRD §12.4).** Monday only in v1, as the PRD's fixed setting says. Sunday start is deferred.
- **Logged time on cycle and module charts (PRD §12.5).** Deferred to v1.1; not in this specification.

**Other defaults**

- **Who approves a week.** The approver is the lead of the project where the person logged the most minutes that week; ties go to the project of the most recent entry. If that project has no lead, the workspace default approver is used; if none is set, all workspace admins see the week in the approvals queue. The approver is fixed when the week is submitted and recalculated after a rejection and resubmission.
- **Timer crossing midnight.** The entry is split at local midnight so that each day is recorded correctly.
- **Typed cell values** set the total for the work item and day; the difference is recorded as a timesheet entry (FR-016).
- **Rounding** defaults to 1 minute (no rounding) and applies when an entry is saved.
- **Per-day totals** are not capped in v1; a day can total more than 24 hours if the person logs it.
- **Work-item deletion with unapproved time** removes those entries after confirmation (see Edge Cases).
- **Calendar feed resumption.** Pressing **Sync now** on a paused feed resumes it and resets the failure count.
- **Calendar hosts on the internal network.** Are fetched only if a workspace admin has allowlisted them in the workspace's calendar-server setting; otherwise the read is refused and reported as "address not permitted". The public-address check is the default.
- **Calendar events.** Each occurrence of a recurring event is its own suggestion; calendar events cancelled after suggestion creation are removed on the next successful read unless already converted.
- **Guests.** Guests can open reports, scoped to projects they belong to, and see hours for those projects; they cannot see value, cost or margin.
- **Approval notifications.** Submit, approve, reject, reopen and feed-paused events notify the relevant person in-app and by email. Edits after submission are recorded in the week's activity but do not notify the approver.
- **CSV import of a week** uses the same columns as the grid (work-item reference, date, hours, description); the exact column layout is decided during planning. Unresolved rows are reported individually.
- **Exports** are generated asynchronously and delivered by a link sent by email that expires after a fixed period; the exact expiry is set during planning.
- **Feature availability.** The instance-level time-tracking feature flag is on by default from the self-managed 1.14 release. Cloud availability is rolled out per plan. Existing projects that already have time tracking enabled gain the feature immediately; no historical data is backfilled.
- **Historical data.** Projects with time tracking enabled before launch start with no entries.
- **Currency.** Each rate records its own currency; a report or export that mixes currencies shows values per currency.
- **Estimates.** Only the "logged vs estimate" display is in scope; estimates are not otherwise changed.
- **Moving a work item to another project** moves its time entries with it; their approval state is unchanged.

**Dependencies on existing features**

- Project-level time-tracking toggle, project lead, and "Billable by default" setting already exist (or are added as described) on projects.
- Work-item visibility and guest access rules already determine who can open a work item and see its Time tab.
- The work-item peek overview header defines how a work item is displayed in the timesheet row.
- In-app and email notification channels already exist and are reused.
- The work-item activity log exists and is extended with time events and week events.

**Out of scope (from the PRD's non-goals)**

- Invoicing, payments and tax handling (exports only).
- Payroll for employees (the payout export is for contractors paid per hour).
- Automatic time capture from IDE or browser activity.
- Changes to story points or time estimates beyond the "logged vs estimate" display.
- Two-way calendar sync; Plane never writes to a calendar.
- Week start other than Monday, non-billable reasons, and time on cycle and module charts (deferred as above).
