# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking` (intended name; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Time Tracking — Worklogs, Timesheets & Billable Reports (PRD doc rev 5, 2026-12-04)."

## Overview

Plane already lets a project turn time tracking on. This feature provides what sits behind that switch: people log time against work items (by timer or by hand), fill in a weekly timesheet across all their projects, connect a calendar feed to turn meetings into timesheet suggestions, submit their week for approval, and have approved time turned into billing and contractor-payout exports and into utilization and profitability reports.

Approved time is the single source of truth for money. Rates are private: only billing managers and workspace admins can see bill rates, cost rates, and anything that reveals them.

## Clarifications

### Session 2026-12-24

Nobody was available to answer questions during this run. The decisions below were made by the specifier and are recorded in the Assumptions section, where each is labelled.

- Q: Should the running timer work across browsers (start on one device, stop on another)? → A: Yes. The timer is held by the server, one per person. Conflicts are resolved by "first stop wins": the first stop saves the entry, and a later stop reports that nothing was running (see Assumptions).
- Q: Is a "non-billable reason" picklist part of v1? → A: No. Deferred to v1.1 as the PRD leans.
- Q: Does the payout export mix currencies in one file? → A: No. One export file per currency (see Assumptions).
- Q: Is a week start other than Monday in v1? → A: No. Monday is fixed for v1.
- Q: Does logged time appear on cycle and module progress charts in v1? → A: No. Deferred to v1.1.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A person working on a work item in a project with time tracking enabled logs time against it, either by running a timer or by entering a duration and date by hand. The work item's Time tab shows every entry, the running total, and what is left against the estimate.

**Why this priority**: Logging time against work is the foundation for every other story: timesheets, approvals, billing and reports all consume these entries. It is also the most-requested capability (top item on the feedback board, and the reason most support tickets about connecting external timers exist).

**Independent Test**: In a project with time tracking on, start a timer on a work item, stop it, confirm the entry appears in the work item's Time tab with the right duration. Then add a manual entry of "1h 30m" for a past date and confirm the totals update. Both can be done without touching the timesheet or approvals.

**Acceptance Scenarios**:

1. **Given** a project with time tracking enabled and a work item in it, **When** a member starts the timer on that work item and later stops it, **Then** a time entry is created for the elapsed duration, the stop form opens with that duration editable, and the entry appears in the work item's Time tab.
2. **Given** a person has a timer running on work item A, **When** they start a timer on work item B, **Then** the timer on A is stopped and saved as an entry, and only B's timer is running.
3. **Given** a member is on a work item's Time tab, **When** they enter "1.5" (hours) or "90m" as the duration with a date and submit, **Then** an entry of 90 minutes is saved on that date.
4. **Given** a project with time tracking disabled, **When** anyone tries to log time on one of its work items, **Then** the request is refused with a clear "time tracking is disabled for this project" message and no entry is created.
5. **Given** a work item that is archived or closed, **When** a member logs wrap-up time on it, **Then** the entry is accepted.
6. **Given** a person has an entry, **When** they edit its duration, description or billable flag before the week containing it is approved, **Then** the change is saved and recorded in the work item's activity.
7. **Given** any member or guest who can open a work item, **When** they open its Time tab, **Then** they see the entries and totals (hours only, see User Story 6 for who sees money).

---

### User Story 2 - Weekly timesheet grid across projects (Priority: P2)

A person opens their timesheet for the current week. It is one grid across all their projects: rows are work items, columns are Monday to Sunday, cells are hours. They add rows from their recent work items or by pasting a link or identifier, and type hours straight into cells. Timer and manual entries from User Story 1 appear in the same cells.

**Why this priority**: The grid is how most people fill in a week, and the workspace-wide view is what separates Plane from per-project logging. It depends on User Story 1's entries and is the input to submission.

**Independent Test**: Open the timesheet for the current week, add a row by pasting a work-item link, type 2 hours into one day's cell, reload, and confirm the row and hours persist. Log a timer entry on another work item in another project and confirm it appears in the grid without any further action.

**Acceptance Scenarios**:

1. **Given** a person opens their timesheet, **When** no timesheet exists for the week yet, **Then** one is created for them for that week, empty, and shown with Monday to Sunday columns.
2. **Given** a person has logged time on work items in three projects during the week, **When** they open the timesheet, **Then** every one of those work items appears as a row, regardless of project.
3. **Given** a person wants to add a row, **When** they type part of a work item's title, **Then** matching work items from the last 30 days (assigned to, created by, commented on or logged time by them) are offered.
4. **Given** a person pastes a full work-item link, an identifier such as `KF-142`, or a work-item ID, **When** they add it as a row, **Then** the row is created and shows that work item's identifier, title, state, priority and project, exactly as the peek overview header does.
5. **Given** a person pastes a link or identifier they cannot see or that does not exist, **When** they try to add it, **Then** the row is refused with a message that does not reveal details of the work item.
6. **Given** a row with no hours, **When** the week is viewed later, **Then** the row is still there.
7. **Given** a person types hours into a cell for a row and day, **When** they save, **Then** their single timesheet entry for that work item and day is created or updated, and the week total updates.
8. **Given** a person clears a cell to zero, **When** they save, **Then** the entry for that work item and day is removed.

---

### User Story 3 - Submit and approve a week (Priority: P3)

A person submits their week when it is complete. The week goes to one approver, chosen automatically from the project where they logged the most time that week. The approver reviews the week, approves it or rejects it with a reason. Approved weeks are locked. People can keep correcting a submitted week until it is approved, so nobody has to recall it to fix a typo.

**Why this priority**: Approval is what makes time billable and payable. It is the gate for the exports and reports that finance relies on, and it is the feature whose absence forced design partners back to their old tools.

**Independent Test**: Log time across two projects for one week, submit it, confirm the approver shown before submission is the lead of the project with the most time, have that approver approve it, and confirm the entries can no longer be edited.

**Acceptance Scenarios**:

1. **Given** a person's week has entries in two projects, **When** they view the timesheet before submitting, **Then** the approver is shown as "Goes to: [name]", where that approver is the lead of the project with the most minutes that week.
2. **Given** two projects tie on minutes that week, **When** the approver is determined, **Then** the project of the most recent entry is used.
3. **Given** the chosen project has no lead, **When** the week is determined, **Then** the workspace's default approver is used, and if none is set, every workspace admin sees the week in their approvals list.
4. **Given** a person has a complete week, **When** they submit, **Then** the week becomes submitted, the approver is notified in the app and by email, and the week shows as submitted.
5. **Given** a person has no hours at all for the week (for example a holiday), **When** they submit, **Then** submission is allowed.
6. **Given** a week is submitted, **When** the author edits an entry in it, **Then** the edit is saved and appears in the week's activity, and the approver is not required to act again.
7. **Given** an approver opens their approvals list, **When** a submitted week is shown, **Then** it has one card with the person, total hours, billable hours and entries grouped by project.
8. **Given** an approver selects several submitted weeks and chooses Approve selected, **When** the action completes, **Then** each selected week is approved, and any week that could not be approved is reported individually with the reason.
9. **Given** an approver rejects a week, **When** they do not give a reason, **Then** rejection is refused. **When** they give a reason, **Then** the week returns to draft, the reason is visible to the author, and the approver is recomputed when the week is submitted again.
10. **Given** a week is approved, **When** anyone tries to edit or delete one of its entries, or the timer is stopped into it, or a calendar suggestion is converted into it, **Then** the change is refused and the week stays as approved.
11. **Given** a workspace admin, **When** they reopen an approved week that is not part of a billing or payout export marked as sent, **Then** the week returns to submitted and its entries become editable again. **When** the week is part of an export marked as sent, **Then** reopening is refused.
12. **Given** a work item has approved time on it, **When** someone tries to delete the work item, **Then** deletion is refused with a message pointing to the logged time.

---

### User Story 4 - Calendar suggestions (Priority: P4)

A person connects their calendar by pasting its read-only ICS address. Meetings from the visible week appear in their timesheet as suggestions they can turn into entries with one click. If an event names a work item (for example `KF-142` in its title), the suggestion arrives already pointing at that work item. If the feed cannot be read, the person is told why in plain terms.

**Why this priority**: Meetings are a large share of many people's time, and suggestions make it fast to fill in a week. This is a strong convenience layer on top of the timesheet, but the timesheet works without it, so it ranks below the core flows.

**Independent Test**: Paste a valid ICS address for a calendar with one meeting titled "Sync KF-142" in the current week. Confirm a suggestion appears on that day, pre-filled with KF-142, and that clicking it creates a timesheet entry. Then paste an invalid address and confirm the panel shows the HTTP status and the start of the response.

**Acceptance Scenarios**:

1. **Given** a person pastes a valid ICS address into the calendar panel, **When** the first read completes, **Then** the panel shows a "Last synced" time and the current week's events appear as suggestions.
2. **Given** an event's title or description contains a work-item identifier, **When** its suggestion is shown, **Then** it is pre-filled with that work item; otherwise the person chooses one.
3. **Given** all-day events or events marked as "free", **When** the feed is read, **Then** they produce no suggestions.
4. **Given** a suggestion, **When** the person clicks it, **Then** a timesheet entry is created with the event's duration on the event's day, and the suggestion is no longer offered.
5. **Given** a feed read fails, **When** the person opens the calendar panel, **Then** it shows the HTTP status (or error type), the time of the failed attempt, and the first 2 KB of what the server returned, so an expired link can be told apart from a login page.
6. **Given** the person clicks Sync now, **When** they have synced within the last minute, **Then** the sync is not repeated and the panel says so.
7. **Given** a person has a feed connected, **When** they have had the timesheet open in the last 7 days, **Then** the feed is read about every 15 minutes.
8. **Given** a feed has failed 10 times in a row, **When** the tenth failure is recorded, **Then** the feed is paused and the person is notified.
9. **Given** a person disconnects their calendar, **When** they confirm, **Then** the feed address is removed and all unconverted suggestions disappear.
10. **Given** a person's feed address is stored, **When** anyone views the calendar panel, **Then** only the host of the address is shown, never the full address.
11. **Given** the feed host is on the customer's private network and listed as a calendar server in workspace settings, **When** the feed is read, **Then** it is read directly. **Given** the host is private and not listed, **When** the feed is read, **Then** it is refused with a clear error.

---

### User Story 5 - Running timer across the workspace (Priority: P1 companion to User Story 1)

While a timer runs, it is visible in the browser tab and in the workspace header with the work-item identifier and elapsed time. It belongs to the person, not the browser, so it is the same from any device.

**Why this priority**: Part of "log time in under ten seconds". It is listed separately because its cross-device behaviour is a distinct design decision, but it is delivered together with User Story 1.

**Independent Test**: Start a timer on one browser, open the workspace on a second browser, and confirm the header shows the same running timer. Stop it on the second browser and confirm the entry is saved once.

**Acceptance Scenarios**:

1. **Given** a timer is running, **When** the person views any page in the workspace, **Then** the header shows the work-item identifier and the elapsed time.
2. **Given** a timer is running on one device, **When** the person opens the workspace on another device, **Then** the same timer is shown and can be stopped there.
3. **Given** a timer was stopped on one device, **When** a second device tries to stop it, **Then** it reports that the timer has already stopped and does not create a second entry.
4. **Given** a timer runs into a week that has since been approved, **When** the person tries to stop it, **Then** the stop is refused and the time is kept as a draft entry the person can move to an open week.

---

### User Story 6 - Rate card and privacy of money (Priority: P5)

Billing managers and workspace admins maintain a rate card: a default bill rate and cost rate per person, plus optional per-project bill-rate overrides, each with an effective-from date. Entries are valued using the rate in effect on their date. Nobody else can see any rate or any amount derived from a rate.

**Why this priority**: The rate card gives the money columns their meaning and is required by the billing and payout exports. Because it is restrictive by design, it is kept apart from the core logging flows, which work in hours alone.

**Independent Test**: Set a bill rate for one person effective from the 1st of a month. Log billable time before and after a later rate change and confirm each entry is valued with the rate in effect on its date. Confirm that a regular member sees hours but no value, cost or rate anywhere.

**Acceptance Scenarios**:

1. **Given** a billing manager or workspace admin, **When** they open the rate card, **Then** they can see and edit default bill and cost rates per person and per-project bill-rate overrides.
2. **Given** a person who is neither a billing manager nor a workspace admin, **When** they try to open the rate card, **Then** they are refused and no rate figures are returned to them.
3. **Given** a rate changes on a given effective date, **When** an entry dated before that date is valued, **Then** the earlier rate is used; entries on or after the date use the new rate.
4. **Given** a project-specific bill-rate override exists for a person, **When** a billable entry on that project is valued, **Then** the override is used instead of the person's default.
5. **Given** a regular member views a work item's Time tab, **When** entries are listed, **Then** each entry shows the person, date, duration, description and billable flag, and no value.
6. **Given** a billing manager views the same Time tab, **When** entries are listed, **Then** each entry also shows its value (duration × bill rate).

---

### User Story 7 - Reports for leads and finance (Priority: P6)

Anyone in the workspace can open three built-in reports (Utilization by person, Hours by project, Profitability by project) and build custom reports by date range, grouping and filters. Saved reports are shared by link; everyone who opens one sees the same figures. Cost and margin appear only for billing managers and workspace admins.

**Why this priority**: Reports answer "where did our time go" for leads and "are we making money" for finance. They read the same data as the exports, so they depend on the earlier stories. Their speed target is demanding but they do not block the core flows.

**Independent Test**: Log and approve time for three people across two projects in a range. Open the Utilization report for that range and confirm the hours match the approved and submitted totals. Save it, open the link as a different member, and confirm the figures match. Confirm the member does not see Cost or Margin.

**Acceptance Scenarios**:

1. **Given** a member opens Reports, **When** they choose a built-in report and a date range, **Then** it shows Hours, Billable hours and Approved hours for the range.
2. **Given** a member views a report, **When** it lists projects, **Then** only projects they are a member of are included.
3. **Given** a billing manager or admin views a report, **When** it lists projects, **Then** all projects are included and the Value, Cost and Margin columns are shown.
4. **Given** a regular member views a report, **When** the report shows money, **Then** only Hours, Billable hours and Approved hours appear. Value, Cost and Margin are not shown or returned to them.
5. **Given** a custom report, **When** the person chooses a grouping (project, person, client, week or label) and filters (project, person, billable, approval status), **Then** the report reflects those choices.
6. **Given** a person saves a report with a name, **When** any other member of the workspace opens the sidebar, **Then** the saved report is listed for them.
7. **Given** a saved report link is shared, **When** a second person opens it, **Then** they see the same figures as the first person, and figures are reused for up to 10 minutes after they were last computed.
8. **Given** a workspace with up to 2 million time entries, **When** a built-in or saved report is opened, **Then** it appears within 1.5 seconds for 95% of openings.

---

### User Story 8 - Billing and payout exports (Priority: P7)

Billing managers and workspace admins export approved time. A billing export lists approved billable entries for a client or project and a month, as CSV or Xero-ready CSV, with the amount for each line. A payout export lists approved hours per contractor for a month with their cost. An export can be marked as sent, which then protects the weeks it contains from being reopened.

**Why this priority**: Exports are the payoff for the whole feature (finance invoices clients and pays freelancers from them), but they consume data produced by everything above, so they come last in the build order.

**Independent Test**: With a month of approved billable time for one client, run a billing export, open the file and confirm only approved billable entries appear, with correct amounts. Run a payout export, confirm one file per currency. Mark the billing export as sent and confirm an admin cannot reopen one of its weeks.

**Acceptance Scenarios**:

1. **Given** a billing manager, **When** they run a billing export for a client and month, **Then** the file contains only approved billable entries for that client in that month, with date, person, work item, description, hours, bill rate and amount.
2. **Given** a billing manager picks the Xero-ready format, **When** the export is produced, **Then** the file uses that layout instead of the standard CSV layout.
3. **Given** a billing manager runs a payout export for a month, **When** the file is produced, **Then** it contains approved hours per contractor and their cost, and it contains one file per currency.
4. **Given** some time in the month is still submitted or draft, **When** an export is run, **Then** that time is excluded.
5. **Given** an export has been produced, **When** the billing manager marks it as sent, **Then** the mark is recorded with the time and the person who ran the export, and the weeks it includes cannot be reopened.
6. **Given** an export is large, **When** it is requested, **Then** it is produced in the background and the requester receives a link by email when it is ready.
7. **Given** a person who is neither billing manager nor workspace admin, **When** they try to run an export, **Then** they are refused.

---

### User Story 9 - Workspace and project settings (Priority: P8)

Workspace admins configure time tracking for the workspace: the default approver, rounding of entries, whether calendar suggestions are on, which internal calendar servers may be read directly, and who is a billing manager. Project admins turn time tracking on or off for their project and set its client name and whether entries are billable by default. The feature can be enabled or disabled for the whole instance.

**Why this priority**: Needed to make the feature usable for real customers (default approver, private calendar servers, billing managers), but each setting has a reasonable default so the core flows work without them.

**Independent Test**: As a workspace admin, set a default approver and rounding to 15 minutes, then log a 7-minute entry and confirm it is recorded as 15 minutes. As a project admin, set a client name and "billable by default" off, then log time and confirm the new entry is non-billable by default.

**Acceptance Scenarios**:

1. **Given** a workspace admin sets the rounding to 15 minutes, **When** an entry is saved, **Then** its duration is rounded up to the next 15-minute step.
2. **Given** a workspace admin sets a default approver, **When** a week's main project has no lead, **Then** that default approver is assigned.
3. **Given** a workspace admin turns off calendar suggestions for the workspace, **When** a person opens the calendar panel, **Then** it says calendar suggestions are turned off for the workspace and no feed is read.
4. **Given** a project admin enables time tracking for a project, **When** members open its work items, **Then** they can log time on them.
5. **Given** a project has "billable by default" off, **When** a person starts a timer or adds a manual entry on it, **Then** the entry starts as non-billable.
6. **Given** a person who is not a workspace admin, **When** they try to change workspace time-tracking settings, **Then** they are refused.
7. **Given** the instance-level time-tracking feature is off, **When** anyone opens the workspace, **Then** no time-tracking pages or controls appear.

---

### Edge Cases

- A person logs more than 1,440 minutes (24 hours) against one entry: the entry is refused, and the message asks them to split it.
- A person types a duration of zero, a negative value, or a value that cannot be read (for example "soon"): the entry is refused with an explanation of accepted formats.
- Two of the person's own sessions save a timesheet cell for the same row and day at the same moment: the last save wins, and no duplicate entry is created for that row and day.
- A work item is moved to a project with time tracking off after time was logged on it: existing entries are kept and visible, but new time cannot be logged until time tracking is turned on again.
- A person is removed from a project after logging time on it: their approved and submitted entries remain in reports and exports; they can no longer log new time on that project.
- A person is moved to a different workspace role (for example from member to guest) while they have a draft week: their draft remains and they keep editing only their own entries.
- An approver is removed from the project or left the workspace while weeks are waiting for them: those weeks are routed to the default approver, or to all workspace admins if none is set.
- A calendar event spans midnight or several days: the suggestion is placed on the day it starts, with the duration capped to the part that falls inside the visible week.
- A calendar event is recurring and an occurrence is edited or cancelled in the feed: each occurrence is tracked separately, and a cancelled occurrence removes its suggestion.
- A calendar feed returns a valid calendar with no events for the week: the panel shows "Last synced" and an empty list, not an error.
- A calendar feed redirects several times to a different host: the redirects are followed up to five hops, and the final host is the one checked against the network rules.
- A calendar feed returns a very large response: reading stops at 5 MB and the feed is reported as failed with a clear "too large" reason.
- A report is opened while its figures are being reused from a recent computation: the figures may be up to 10 minutes old, and the report shows when they were computed.
- An export is requested for a month in which there is approved time for a client in a currency that differs from the rate currency: the amount uses the rate's currency and the file states it.
- A billing manager's role is removed while an export is being produced: the export completes for the request already made, and the manager can no longer request new exports or see the rate card.
- A work item with approved time is deleted by a project admin: deletion is refused even for admins.
- A guest on a client project tries to log time on a work item that belongs to a different project in the same workspace: refused, because guests act only inside projects they are part of.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: The system MUST store a time entry with a work item, a person, a date, a duration in whole minutes (from 1 to 1,440), an optional description of up to 2,000 characters, a billable flag, and a source (timer, manual, timesheet, calendar or API).
- **FR-002**: Each person MUST have at most one running timer at a time; starting a timer on another work item MUST stop and save the running one first.
- **FR-003**: Time MUST be loggable on any work item whose project has time tracking enabled. When it is disabled, the system MUST refuse the entry with the message "time tracking is disabled for this project". Archived and closed work items MUST accept time.
- **FR-004**: Members and guests MUST be able to log time only as themselves. Project admins MUST additionally be able to log and edit time for anyone in their project.
- **FR-005**: A person MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-006**: Time entries MUST be available to external integrations (the public API) with the same rules as the in-app flows, so an existing desktop timer can log time.
- **FR-007**: Each work item's Time tab MUST show all entries newest first, with the person's avatar, date, duration, description and billable flag, and totals for logged time and, where the project uses time estimates, the estimate and what remains.
- **FR-008**: Every person who can open a work item MUST be able to see its Time tab.
- **FR-009**: The system MUST accept durations in forms such as "1h 30m", "1.5" (hours), and "90m", and a date, and MUST store them as whole minutes.
- **FR-010**: Duration rounding set by the workspace (1, 5, 6 or 15 minutes) MUST be applied when an entry is saved.

**Timesheets**

- **FR-011**: Each person MUST have one timesheet per ISO week, starting Monday in the person's own timezone. It MUST be created when the week is first opened or first receives an entry.
- **FR-012**: The timesheet MUST list every work item the person logged time on in that week, plus any rows they added themselves.
- **FR-013**: Adding a row MUST accept a work-item link, an identifier of the form `PROJ-123`, or a work-item ID, and MUST resolve it on the server so that the same input works in the grid, the public API and the week's CSV import. The returned row MUST show identifier, title, state, priority and project.
- **FR-014**: A row MUST persist for its week even with no hours.
- **FR-015**: The grid MUST suggest work items the person was assigned, created, commented on or logged time on in the last 30 days while they type.
- **FR-016**: Saving a cell MUST create, update or (when set to zero) remove the person's single timesheet entry for that work item and day. Entries from the timer, manual entry, calendar and API MUST appear in the same cells.
- **FR-017**: A person MUST be able to import a week's rows and hours from a CSV file.
- **FR-018**: Submitting a week MUST be allowed with zero hours.

**Calendar suggestions**

- **FR-019**: Each person MUST be able to connect at most one calendar feed per workspace, by pasting a read-only ICS address.
- **FR-020**: The feed address MUST be stored encrypted and MUST never be shown in full again; only its host is shown.
- **FR-021**: Feeds MUST be read about every 15 minutes while the person has opened their timesheet in the last 7 days, and on Sync now, which MUST be limited to once per minute.
- **FR-022**: Suggestions MUST be generated for events in the current and previous week, ignoring all-day events and events marked as "free".
- **FR-023**: A suggestion MUST be pre-filled with a work item when the event title or description contains a work-item identifier. Otherwise the person chooses one.
- **FR-024**: The calendar panel MUST show the last successful sync time and, when the last read failed, the HTTP status or error type, the time of the failure, and the first 2 KB of the response.
- **FR-025**: After 10 consecutive failed reads, the feed MUST be paused and the person notified.
- **FR-026**: Feed reads MUST follow up to five redirects, MUST be limited to 20 seconds and 5 MB, and MUST be refused for private network addresses unless the host is listed under the workspace's calendar servers setting.
- **FR-027**: Disconnecting a feed MUST remove the address and all unconverted suggestions.
- **FR-028**: Calendar suggestions MUST never write back to the calendar.

**Approval**

- **FR-029**: Each submitted week MUST be routed to exactly one approver: the lead of the project where the person logged the most minutes that week; ties go to the project of the most recent entry; if that project has no lead, the workspace default approver; if none is set, every workspace admin.
- **FR-030**: The approver MUST be shown on the timesheet before submission ("Goes to: [name]"), and the approver assigned at submission MUST be kept with the week. It MUST be recalculated when a rejected week is submitted again.
- **FR-031**: Submitting MUST move a week from draft to submitted and notify its approver in the app and by email.
- **FR-032**: Authors MUST be able to keep editing a submitted week's entries until it is approved. Each edit MUST appear in the week's activity.
- **FR-033**: Approve and Reject MUST be available to the week's approver and to workspace admins. Approve selected MUST approve each selected week individually and report any that failed, with the reason.
- **FR-034**: Approve MUST set the week and all its entries to approved, and MUST record who approved and when.
- **FR-035**: Reject MUST require a reason, MUST return the week to draft, and MUST make the reason visible to the author.
- **FR-036**: Approved weeks and their entries MUST NOT be editable, deletable, or receive timer stops, calendar conversions or API writes.
- **FR-037**: Only workspace admins MUST be able to reopen an approved week, and only if it is not part of an export marked as sent. Reopening MUST return the week to submitted.
- **FR-038**: The system MUST refuse deleting a work item that has approved time on it, with a message that points to the logged time.
- **FR-039**: Actions on time entries and weeks (create, update, delete, submit, approve, reject, reopen) MUST be recorded in the work item's activity and in the week's activity.

**Rates**

- **FR-040**: A rate card MUST hold, per person, a default bill rate and a cost rate, and optional per-project bill-rate overrides, each with a currency and an effective-from date.
- **FR-041**: Each entry MUST be valued using the rate in effect on its date, with a project override taking precedence over the person's default.
- **FR-042**: The rate card MUST be visible and editable only by billing managers and workspace admins.
- **FR-043**: Rates, costs, values and margins MUST NOT appear in any response, view, report or export to anyone other than billing managers and workspace admins.

**Reports and exports**

- **FR-044**: Reports MUST offer three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports with a date range, grouping (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-045**: Reports MUST show Hours, Billable hours and Approved hours to every workspace member. Value (billable hours × bill rate) MUST be shown only to billing managers and workspace admins. Cost (hours × cost rate) and Margin MUST be shown only to billing managers and workspace admins.
- **FR-046**: Reports MUST include only projects the viewer is a member of, except for workspace admins and billing managers, who see all projects.
- **FR-047**: A report MUST be savable with a name. Saved reports MUST be visible to every member of the workspace and MUST be shareable by link.
- **FR-048**: Reports MUST show the same figures to everyone who opens them within the same reuse window, and MUST show when the figures were computed. Figures MAY be reused for up to 10 minutes; entry changes do not need to refresh them.
- **FR-049**: Built-in and saved reports MUST open within 1.5 seconds for 95% of openings in workspaces with up to 2 million time entries.
- **FR-050**: A billing export MUST include only approved billable entries for a chosen client or project and a month, with date, person, work item, description, hours, bill rate and amount. It MUST be available as CSV or as a Xero-ready CSV.
- **FR-051**: A payout export MUST include only approved hours per contractor for a chosen month and their cost. It MUST produce one file per currency.
- **FR-052**: Exports MUST read live approved data, MUST run in the background, and MUST deliver a download link by email when ready.
- **FR-053**: Each export MUST be recorded with its kind, period, scope, who ran it, and when it was marked as sent. An export MAY be marked as sent once.

**Permissions and visibility**

- **FR-054**: Only billing managers and workspace admins MUST be able to run exports and manage rates. Billing managers MUST be granted and removed per person by workspace admins.
- **FR-055**: Any workspace member or guest MUST be able to fill in and submit their own timesheet. Guests MUST be able to log time only on work items in projects they are part of.
- **FR-056**: Each time-tracking action MUST be refused with a clear message to anyone who lacks the permission, and MUST not reveal the existence of data the person cannot see.

**Settings and rollout**

- **FR-057**: The feature MUST be controllable by an instance-level flag, on by default from the 1.14 release.
- **FR-058**: Workspace admins MUST be able to set the default approver, the rounding (1, 5, 6 or 15 minutes), whether calendar suggestions are on (default on), and the list of calendar servers on the customer's network (hostnames or CIDR ranges).
- **FR-059**: Project admins MUST be able to turn time tracking on or off for their project, set its client name, and set whether its entries are billable by default (default on).
- **FR-060**: The feature MUST behave the same on cloud and self-managed deployments.

### Key Entities *(include if feature involves data)*

- **Time Entry**: One block of time on one work item by one person on one date. Has a duration in minutes, an optional description, a billable flag, a source, a link to the week it belongs to, and an approval status that mirrors that week.
- **Timesheet**: One person's record for one ISO week. Holds the week's status (draft, submitted, approved), its approver, who approved it and when, and the reason for any rejection.
- **Timesheet Row**: A work item listed on a person's timesheet for a week, kept even when it has no hours, with an order for display.
- **Running Timer**: The single active timer for a person, pointing at one work item and recording when it started.
- **Calendar Feed**: A person's connected calendar in a workspace: its encrypted address, host, last successful sync, last result, failure count and paused state.
- **Calendar Suggestion**: A meeting read from a feed that a person may convert into a time entry; identified by its event and occurrence, with start, end, title, an optional work item, and the entry it became, if any.
- **Rate**: A person's default bill and cost rate, or a per-project bill-rate override, with currency and effective-from date.
- **Time Report**: A named report definition (date range, grouping, filters), created by a person and shared by link.
- **Time Export**: A billing or payout export for a period and scope, with the file produced, who ran it, and when it was marked as sent.
- **Member Flags**: A billing-manager flag on a workspace member, and a client name and billable-by-default setting on a project.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log a timed or manual entry from the work item, the timesheet, or a calendar suggestion in under 10 seconds, measured from opening the place they log time to the entry appearing.
- **SC-002**: At least 80% of projects with time tracking enabled have at least one time entry in a given week within the first two months after release.
- **SC-003**: At least 90% of people who open a timesheet for a week can submit it without help from support.
- **SC-004**: The median time from a week being submitted to it being approved is under 24 hours.
- **SC-005**: Approved weeks are never changed afterwards by anyone except a workspace admin who reopens them, verified in every test run by checking that no entry of an approved week changes.
- **SC-006**: No export contains an entry that is not approved, verified by comparing every export row with its approval status.
- **SC-007**: A regular member can see zero rate, cost, value or margin figures anywhere in the product, verified across the work item, timesheet, report and export views.
- **SC-008**: Built-in and saved reports open within 1.5 seconds for 95% of openings in workspaces with up to 2 million entries.
- **SC-009**: When 60 people open the same saved report within 10 minutes, they all see identical figures.
- **SC-010**: At least 95% of calendar feed read failures show the HTTP status or error type and the first part of the response to the person, so they can tell an expired link from a login page without contacting support.
- **SC-011**: Calendar suggestions are converted into time entries by at least 30% of people who connect a calendar within the first month.
- **SC-012**: The feature works the same on cloud and self-managed installs, verified by running the same acceptance scenarios on both.

## Assumptions

- **Scope of v1**: Everything in the PRD's functional requirements and user flows is in v1, except the items listed under "Out of scope" below.
- **Out of scope for v1 (decided)**: non-billable reason picklist (deferred to v1.1, PRD §12 item 2); week start other than Monday (PRD §12 item 4); logged time on cycle and module progress charts (PRD §12 item 5); invoicing, payments, tax, payroll, automatic activity capture, two-way calendar sync, and estimate rework (PRD §3).
- **Timer across browsers (decided)**: The running timer is held by the server, one per person, so it can be stopped from any device. If it is stopped twice, the first stop saves the entry and the second stop reports that nothing was running. This resolves PRD §12 item 1 in the direction the PRD leaned.
- **Payout currencies (decided)**: The payout export produces one file per currency rather than mixing currencies in one file, since converting currencies is out of scope. This resolves PRD §12 item 3. Billing exports use the rate's currency and state it in the file.
- **Value visibility (decided, please review)**: The PRD lists Value among the report columns and asks that clients' cost per work item be visible to leads (Kestrel), but its goal 4 and FR-020 restrict rates and anything that reveals them to billing managers and workspace admins. Value on a single entry or on a person's row reveals that person's bill rate, so this spec shows Value to billing managers and workspace admins only. Hours and billable hours are visible to everyone. Leads who want to see client cost per project can be served by a billing manager's report; a per-project value for leads is a candidate for v1.1 once the design partners confirm.
- **Rounding default**: Entries are not rounded unless a workspace admin sets rounding; the default is 1 minute (no change).
- **Default billable**: A project's "billable by default" is on unless a project admin turns it off, which matches the PRD.
- **Week boundaries**: Weeks are ISO weeks starting Monday in the person's timezone. A time entry belongs to the week that contains its date.
- **Default approver absent**: If neither the project lead nor a default approver exists, every workspace admin sees the week and any of them may approve or reject it.
- **Approver change on resubmission**: Recalculated only when a rejected week is submitted again; approvers of submitted weeks are not changed automatically when project leads change.
- **Re-notification on edits**: Edits to a submitted week do not re-notify the approver; they appear in the week's activity, as the PRD describes.
- **Approve selected**: Each selected week is processed on its own, so one failure does not block the others.
- **Calendar read cadence**: The 15-minute cadence and the 7-day "recently open" window are as stated in the PRD; a person whose timesheet was not opened in 7 days stops being polled and resumes on their next visit or on Sync now.
- **Calendar failure notification**: The person is notified in the app and by email when their feed is paused.
- **Private calendar hosts**: Customers add the hostnames or address ranges of their own calendar servers to the workspace setting; the system does not guess which hosts are private beyond the standard public-address check.
- **Report reuse window**: Ten minutes, as the PRD specifies; entry changes do not refresh reused figures. Exports always read live data.
- **Export delivery**: Export files are delivered as a link emailed to the person who requested them, and the link has a limited lifetime set by the platform's existing file-delivery defaults.
- **Reopening and exports**: Reopening is blocked once a week is part of an export that has been marked as sent; before that, the admin can reopen and the week will simply be excluded from later exports until re-approved.
- **Guests and projects**: Guests can log time only on work items in projects they belong to, and can submit a timesheet for their own time, as the PRD describes.
- **Time estimates**: The totals bar shows estimate and remaining only where the project already uses time estimates; no new estimate behaviour is introduced.
- **Existing features reused**: Project time-tracking toggle, project lead setting, guest and member roles, in-app and email notifications, and the existing file export and delivery pattern are reused rather than rebuilt.
- **Dependencies**: The work-item identifiers and links, the peek overview header layout, and the project and workspace roles already exist and are relied on as they are.
- **Localization**: New user-facing text follows the project's existing translation process.
