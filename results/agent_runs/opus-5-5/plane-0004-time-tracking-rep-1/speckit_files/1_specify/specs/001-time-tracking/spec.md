# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): *Time Tracking — Worklogs, Timesheets & Billable Reports* (PRD rev 5, 2026-12-04, Jira epic WM-1820). Worklogs on work items (timer, manual entries, Time tab), a weekly workspace-level timesheet, calendar-feed suggestions, submit & approve with locking, a workspace rate card, utilization/profitability reports and monthly billing and contractor-payout exports built from approved time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project that has time tracking turned on. They start a timer from the work-item header, or click **Log time** in the work item's **Time** tab and type a duration (`1h 30m`, `1.5`, `90m`) and a date. When they stop the timer, a small form lets them adjust the duration, add a description and set **Billable** (pre-set from the project's "billable by default" setting). The Time tab shows a totals bar (logged, estimate if the project uses time estimates, remaining) and the list of entries, newest first.

**Why this priority**: Everything else in the feature (timesheets, approvals, reports, exports) is built on time entries. On its own it already removes the need for a second tool for teams that only want to know where time went.

**Independent Test**: Turn time tracking on for a project, log time on a work item with the timer and manually, and confirm the entries and totals appear in the Time tab and can be edited and deleted by their author.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a project member viewing one of its work items, **When** they start the timer, wait, and stop it, **Then** a form opens pre-filled with the elapsed duration rounded to the workspace rounding setting, and saving it creates an entry with source "timer" for today.
2. **Given** a running timer on work item A, **When** the same person starts a timer on work item B (in any browser or device), **Then** the timer on A stops, its time is saved as an entry on A, and the timer on B starts.
3. **Given** the Time tab of a work item, **When** a person clicks **Log time** and enters `1h 30m` for yesterday, **Then** an entry of 90 minutes with source "manual" is created on yesterday's date and the totals bar updates.
4. **Given** a project with time tracking off, **When** anyone tries to log time on one of its work items (through the app or the public API), **Then** the request is refused with the error code `time_tracking_disabled` and no entry is created.
5. **Given** a closed or archived work item in a project with time tracking on, **When** a member logs time on it, **Then** the entry is accepted.
6. **Given** a project member who is not a project admin, **When** they try to log or edit time on behalf of another person, **Then** the request is refused.
7. **Given** a project admin, **When** they log time on behalf of another member of the same project, **Then** the entry is created for that person and the work item's activity records who created it on whose behalf.
8. **Given** a person who is neither a billing manager nor a workspace admin, **When** they view a work item's Time tab, **Then** they see hours, descriptions and billable flags for every entry but no monetary value; **Given** a billing manager or workspace admin, **Then** each entry also shows its value (duration × the person's effective bill rate).

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens **Time → My timesheet**, which shows the current week (Monday–Sunday) as a grid: rows are work items, columns are days, cells are hours. They add rows by searching their recent work items or by pasting a work-item link, identifier (`KF-142`) or work-item ID. Each row shows the work item's identifier, title, state, priority and project. Typing hours in a cell creates or updates their single timesheet entry for that work item and day; timer and manual entries for the same work item and day are shown in the same cell.

**Why this priority**: One timesheet per person per week across all their projects is the core weekly habit and the unit that is submitted and approved.

**Independent Test**: Open the timesheet for the current week, add rows by search and by pasted link, enter hours in cells, reload, and confirm rows and hours persist and match the entries shown on the work items' Time tabs.

**Acceptance Scenarios**:

1. **Given** a person with no timesheet for the current week, **When** they open My timesheet, **Then** an empty draft timesheet for the week is created and shown.
2. **Given** an open timesheet, **When** the person pastes `https://<host>/<workspace>/browse/KF-142/`, `KF-142` or the work item's ID into **Add row**, **Then** the work item is resolved and a row appears showing its identifier, title, state, priority and project.
3. **Given** a pasted link, identifier or ID for a work item the person is not allowed to see (not a member of its project, a guest without visibility of that work item, or a different workspace), **When** they try to add it as a row, **Then** the system responds exactly as if the work item did not exist and reveals none of its details.
4. **Given** a work item the person can see but whose project has time tracking off, **When** they try to add it as a row, **Then** they are told time tracking is off for that project and no row is added.
5. **Given** a row with no hours, **When** the person reloads the week later, **Then** the row is still there.
6. **Given** a row for KF-142, **When** the person types `2` into Tuesday's cell, **Then** a 120-minute timesheet entry is created for KF-142 on Tuesday; **When** they later change it to `1.5`, **Then** the same entry is updated to 90 minutes; **When** they clear it, **Then** that entry is removed. Timer and manual entries for the same day are left untouched.
7. **Given** the search box in **Add row**, **When** the person types part of a title, **Then** results are limited to work items they were assigned, created, commented on or logged time on in the last 30 days and can still see.

---

### User Story 3 - Submit a week and have it approved (Priority: P1)

Before submitting, the timesheet shows who the week will go to ("Goes to: Ana Ruiz"). The person clicks **Submit week**; the week becomes "submitted" and the approver is notified in-app and by email. The author can keep correcting entries while the week is submitted. The approver opens **Time → Approvals**, sees one card per week routed to them (person, total hours, billable hours, entries grouped by project), and can comment, **Reject** with a reason (week goes back to draft) or **Approve**. **Approve selected** approves several weeks at once. An approved week and all its entries are locked.

**Why this priority**: Approved time is the single source of truth for billing and payouts; without approval, exports cannot be produced.

**Independent Test**: Submit a week with entries in two projects, confirm it is routed to the lead of the project with the most minutes, approve it as that lead, and confirm the week and its entries can no longer be edited by the author.

**Acceptance Scenarios**:

1. **Given** a draft week with 10 h in project P (lead: Ana) and 4 h in project Q (lead: Ben), **When** the author views the timesheet, **Then** it shows "Goes to: Ana"; **When** they submit, **Then** the week is "submitted", Ana is recorded as its approver and is notified.
2. **Given** a week whose main project has no lead and a workspace default approver is set, **When** it is submitted, **Then** it goes to the default approver; **Given** no default approver either, **Then** every workspace admin sees it in Approvals.
3. **Given** a person who is the lead of the main project of their own week, **When** they submit it, **Then** they are not chosen as their own approver; the week goes to the default approver, or to the workspace admins if none is set (or if the default approver is the author).
4. **Given** a submitted week, **When** the author edits, adds or deletes entries, **Then** the changes are saved and recorded in the week's activity, and the approver's card reflects them.
5. **Given** an approver viewing a week's card, **When** the author changes that week after the card was loaded and the approver then clicks Approve, **Then** the approval is refused with a message that the week changed and the card is refreshed so the approver can review the current entries.
6. **Given** a submitted week, **When** its approver (or a workspace admin) approves it, **Then** the week and every entry in it become "approved", and who approved it and when are recorded.
7. **Given** a submitted week, **When** the approver rejects it without a reason, **Then** the rejection is refused; **When** they give a reason, **Then** the week returns to draft, the author is notified with the reason, and the next submission recomputes the approver.
8. **Given** an approved week, **When** the author (or a project admin) tries to edit or delete one of its entries, add an entry to it, stop a timer into it or convert a calendar suggestion into it, **Then** the change is refused.
9. **Given** an approved week not included in any export marked as sent, **When** a workspace admin reopens it, **Then** it returns to "submitted" and its entries become editable again; **Given** it is included in an export marked as sent, **Then** reopening is refused.
10. **Given** a person who is neither the week's approver nor a workspace admin, **When** they try to approve, reject or view the week's approval card, **Then** the request is refused.
11. **Given** a week with zero hours (holiday), **When** the author submits it, **Then** submission succeeds.
12. **Given** a work item with approved time, **When** anyone tries to delete the work item, **Then** deletion is refused with a message pointing to the approved time.

---

### User Story 4 - Maintain the rate card (Priority: P2)

A billing manager or workspace admin opens **Settings → Billing rates** and sets, per person, a default bill rate and cost rate with an effective-from date, plus optional per-project bill-rate overrides. Workspace admins grant the billing-manager flag per member in Settings → Members.

**Why this priority**: Rates are needed for value, cost and margin in reports and for exports, but hour tracking and approvals work without them.

**Independent Test**: As a billing manager, set a person's rate effective from the 1st of a month and a higher rate from the 15th, and confirm entries before and after the 15th are valued at the respective rates; confirm a regular member cannot view the rate card.

**Acceptance Scenarios**:

1. **Given** a person with bill rate 100 from 1 March and 120 from 15 March, **When** entries dated 10 March and 20 March are valued, **Then** they use 100 and 120 respectively.
2. **Given** a per-project bill-rate override for a person on project P, **When** their entries on P are valued, **Then** the override is used instead of their default bill rate; cost always uses the person's cost rate.
3. **Given** a workspace member or guest who is neither a billing manager nor a workspace admin, **When** they try to view or change the rate card, **Then** the request is refused.
4. **Given** a workspace admin, **When** they toggle the billing-manager flag for a member, **Then** that member immediately gains or loses rate-card, cost/margin and export access.

---

### User Story 5 - Reports (Priority: P2)

Leads and finance open **Time → Reports** and pick one of three built-in reports (Utilization by person, Hours by project, Profitability by project) or build a custom one: date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status). Columns are Hours, Billable hours and Approved hours for everyone; billing managers and workspace admins additionally see Value, Cost and Margin. Reports can be saved by name (visible to everyone in the workspace) and shared by link.

**Why this priority**: Answers "where did our time go" and "are we making money on this client"; depends on entries (P1) and, for money columns, rates (P2).

**Independent Test**: Seed entries across projects, open each built-in report as a project member, a billing manager and a workspace admin, and confirm row scope and columns differ as required and that opening a saved report twice in a row shows identical figures.

**Acceptance Scenarios**:

1. **Given** a member who belongs to projects P and Q but not R, **When** they open any report, **Then** only time from P and Q is included and totals do not include R in any way.
2. **Given** a billing manager or workspace admin, **When** they open a report, **Then** time from all projects is included and Value, Cost and Margin columns are shown.
3. **Given** a member who is not a billing manager or workspace admin, **When** they open a report (including one saved or shared by a billing manager), **Then** the results contain no Value, Cost, Margin, rate or other monetary figure, and no data from projects they are not a member of.
4. **Given** a saved report, **When** several people with the same visibility open it within the freshness window, **Then** they all see identical figures and the "as of" time of the figures is shown.
5. **Given** a shared report link, **When** someone who is not a member of the workspace opens it, **Then** access is refused.
6. **Given** a workspace with 2 million time entries, **When** a built-in or saved report is opened, **Then** results appear within 1.5 seconds for 95% of opens.

---

### User Story 6 - Billing and payout exports (Priority: P2)

A billing manager or workspace admin runs a **Billing export** (approved billable entries for one client or project and one month: date, person, work item, description, hours, bill rate, amount; plain CSV or Xero-ready CSV) or a **Payout export** (approved hours per contractor for a month × their cost rate). They receive a download link when the file is ready and can mark an export as sent.

**Why this priority**: Turns approved time into money; the final step of the goal "approved weeks are the single source of truth".

**Independent Test**: With a mix of approved and unapproved entries in a month, run both exports and confirm only approved entries appear with correct rates and amounts, and that a regular member cannot run or download exports.

**Acceptance Scenarios**:

1. **Given** a month with approved and not-yet-approved billable entries for client C, **When** a billing manager runs a billing export for C and that month, **Then** only approved billable entries are included, each with the bill rate effective on its date and amount = hours × rate.
2. **Given** approved hours for contractors in a month, **When** a payout export is run, **Then** each contractor's approved hours × their effective cost rate are listed, split into one section (or file) per currency.
3. **Given** an export, **When** it is marked as sent, **Then** the weeks it covers can no longer be reopened.
4. **Given** a description beginning with `=`, `+`, `-`, `@`, tab or carriage return, **When** it is written to an export file, **Then** it is neutralised so spreadsheet applications do not treat it as a formula.
5. **Given** a member who is not a billing manager or workspace admin, **When** they try to run, list or download an export, **Then** the request is refused.

---

### User Story 7 - Calendar suggestions (Priority: P3)

In **My timesheet → Calendar**, a person pastes their calendar's ICS address (Google secret address, Outlook published calendar, iCloud public calendar, Nextcloud/SOGo, on-prem Exchange). Events of the visible week appear as grey suggestion chips in the day columns, pre-filled with a work item when the event title or description contains an identifier such as `KF-142`. Clicking a chip turns it into an entry. The panel shows Last synced, a **Sync now** button, and — when the feed can't be read — the HTTP status and the first 2 KB of what the server returned.

**Why this priority**: Large adoption lever for meeting-heavy teams, but the timesheet is fully usable without it.

**Independent Test**: Connect a test ICS feed with timed, all-day and "free" events, confirm only timed busy events of the current and previous week appear as suggestions, convert one into an entry, and confirm an unreachable feed shows its status and excerpt.

**Acceptance Scenarios**:

1. **Given** a connected feed containing a 1-hour busy meeting titled "KF-142 review" this week, **When** the feed syncs, **Then** a suggestion for that day pre-filled with KF-142 appears; clicking it creates a 60-minute entry with source "calendar" (only if the person can see KF-142 and its project has time tracking on).
2. **Given** all-day events, events marked "free" and events older than the previous week, **When** the feed syncs, **Then** no suggestions are created for them.
3. **Given** a feed address whose host (or any redirect hop) resolves to a private, loopback, link-local or otherwise non-public address that is not on the workspace's "calendar servers on your network" list, **When** a sync runs, **Then** nothing is fetched from that address and the panel shows the feed as blocked.
4. **Given** a feed that returns HTTP 401 with a login page, **When** a sync runs, **Then** the panel shows status 401 and the first 2 KB of the returned page.
5. **Given** a connected feed, **When** the person views the panel, **Then** only the feed's host is shown, never the full address.
6. **Given** **Sync now** was used less than a minute ago, **When** it is clicked again, **Then** no new sync is started and the person is told when they can retry.
7. **Given** a feed that has failed 10 times in a row, **When** the 10th failure is recorded, **Then** the feed is paused and the person is notified.
8. **Given** a connected feed, **When** the person disconnects it, **Then** the stored address and all unconverted suggestions are deleted; entries already created from suggestions remain.

---

### User Story 8 - Workspace and project time-tracking settings (Priority: P3)

Workspace admins configure **Settings → Time tracking**: default approver, rounding (1, 5, 6 or 15 minutes), calendar suggestions on/off, and the list of calendar servers on the customer's own network. Project admins set the existing **Time tracking** toggle plus **Client name** and **Billable by default** in Project settings → Features. An instance-level **Time tracking** feature flag controls availability.

**Why this priority**: Defaults make the feature usable without configuration; settings tune it.

**Independent Test**: Change each setting and confirm the corresponding behaviour changes (routing to the default approver, rounding of timer entries, hiding calendar suggestions, billable default on new entries).

**Acceptance Scenarios**:

1. **Given** rounding set to 15 minutes, **When** a timer runs for 7 minutes and is stopped, **Then** the proposed duration is 15 minutes (rounded up to the next increment, minimum one increment).
2. **Given** calendar suggestions turned off for the workspace, **When** anyone opens their timesheet, **Then** no calendar panel or suggestions are shown and no feeds are synced.
3. **Given** a person who is not a workspace admin, **When** they try to change workspace time-tracking settings, **Then** the request is refused.
4. **Given** the instance feature flag is off, **When** anyone opens Time or calls a time-tracking endpoint, **Then** the feature is not available.

---

### Edge Cases

- **Timer longer than a day**: a stopped timer whose elapsed time exceeds 1,440 minutes is capped at 1,440 minutes on the start date and the person is asked to confirm or adjust before saving; a timer is never split across days automatically.
- **Timer started on one day, stopped after midnight**: the entry is dated on the start date (in the person's timezone).
- **Timer on a work item that becomes unavailable** (project time tracking turned off, person removed from the project, work item deleted): stopping the timer discards it with a message; nothing is saved.
- **Timer stop into an approved week**: refused; the person is told the week is approved and the timer is discarded or can be saved to a different date in an open week.
- **Cell totals over 24 h**: the sum of all of a person's entries on one day may not exceed 1,440 minutes; writes that would exceed it are refused.
- **Duration parsing**: `1.5` means 1.5 hours; `90` without unit means 90 minutes; `0`, negative values or unparseable input are rejected with a message.
- **Timezone change mid-week**: the week a date belongs to is determined by the entry's date (a calendar date), so changing timezone does not move existing entries between weeks.
- **Concurrent edit and approval**: an entry write and an approval of the same week can never interleave so that an entry is changed after the week is approved; one of them wins and the other is refused or re-validated.
- **Approver changes after submission**: if the stored approver loses access (removed from the workspace, or no longer lead and no longer a member), the week is re-routed using the same rules and the new approver is notified.
- **Author edits after submission that change the main project**: the stored approver keeps the week, but the approval card highlights that most of the week's time is now in a different project and names that project's lead; workspace admins can still approve.
- **Rejected then resubmitted**: approver is recomputed on resubmission.
- **Person removed from a project**: their existing entries stay (and stay in reports for viewers who can see that project); they can no longer log new time on it, and its rows in future weeks are hidden.
- **Person removed from the workspace**: their running timer is discarded, their calendar feed is deleted, and submitted weeks remain in approvals.
- **Project deleted or archived with approved time**: archiving is allowed; deletion is refused while the project has approved time, mirroring the work-item rule.
- **Work item moved to another project**: its entries move with it; if the destination has time tracking off, the move is still allowed and existing entries are kept, but no new time can be logged.
- **No rate effective on an entry's date**: value, cost and margin for that entry are shown as "no rate" (not zero) to billing managers and the export lists it in a "missing rate" section rather than at 0.
- **Multiple currencies**: values are never summed across currencies; reports and exports group money columns by currency.
- **Calendar feed larger than 5 MB, slower than 20 s, more than 5 redirects or not valid ICS**: the sync fails with a clear status (e.g. "too large", "timeout", "too many redirects", "not a calendar") and the excerpt.
- **Recurring calendar events**: each occurrence in the window is a separate suggestion; edits to the series update unconverted suggestions; converted suggestions are never changed by later syncs.
- **Event identifier in calendar referring to a work item the person can't see**: the suggestion is shown without a pre-filled work item.
- **Saved report deleted while someone has it open**: the link then shows "report not found".
- **Report definition references a project the viewer can't see** (e.g. a shared saved report filtered to project R): those rows are silently excluded for that viewer.

## Requirements *(mandatory)*

### Functional Requirements

**Time entries (worklogs)**

- **FR-001**: A time entry MUST record a work item, a person, a date, a duration in whole minutes between 1 and 1,440, an optional description of at most 2,000 characters, a billable flag and a source (timer, manual, timesheet, calendar, api).
- **FR-002**: The system MUST allow time to be logged only on work items whose project has time tracking turned on; otherwise it MUST refuse with the error code `time_tracking_disabled`. Closed and archived work items MUST accept time.
- **FR-003**: Only members and guests of a work item's project who can view that work item MUST be able to log time on it. Members and guests MUST only log, edit and delete time as themselves.
- **FR-004**: Project admins MUST be able to log, edit and delete time on behalf of anyone who is currently a member or guest of that project, only for work items in that project; every such action MUST record the acting person in the activity.
- **FR-005**: A person MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-006**: The billable flag on a new entry MUST default to the project's "billable by default" setting (default: on).
- **FR-007**: Each person MUST have at most one running timer per workspace, kept server-side so it is visible and stoppable from any browser or device. Starting a timer while another is running MUST stop and save the running one first.
- **FR-008**: The running timer MUST be shown in the workspace header with the work item identifier and elapsed time.
- **FR-009**: Stopping a timer MUST propose the elapsed duration rounded per the workspace rounding setting and let the person edit duration, description and billable flag before saving.
- **FR-010**: Manual entry MUST accept durations in the forms `1h 30m`, `1.5` (hours) and `90m`, and a date.
- **FR-011**: A work item's Time tab MUST be visible to everyone who can open the work item and MUST show a totals bar (logged; and when the project uses time estimates, estimate and remaining) and the list of entries newest first with the person, date, duration, description and billable flag.
- **FR-012**: Monetary value of entries (duration × effective bill rate) MUST be shown in the Time tab only to billing managers and workspace admins. For everyone else, no monetary figure or rate MUST be returned at all (not merely hidden in the interface).
- **FR-013**: The public API MUST expose time entries (list, create, update, delete) with exactly the same permission, locking, validation and rate-privacy rules as the app; entries created through it MUST have source "api".
- **FR-014**: Creating, updating and deleting an entry MUST be recorded in the work item's activity.
- **FR-015**: The sum of one person's entries on one date MUST NOT exceed 1,440 minutes.

**Timesheets**

- **FR-016**: The system MUST keep exactly one timesheet per person per workspace per ISO week (Monday–Sunday), created when the person first opens the week or first logs time in it.
- **FR-017**: An entry MUST belong to the week of its date; the person's timezone is used to determine "today" and the default week, not to move existing entries.
- **FR-018**: The timesheet grid MUST list every work item the person logged time on that week plus rows they added; rows MUST persist even with no hours.
- **FR-019**: Adding a row MUST accept a work-item link, an identifier (`PROJ-123`) or a work-item ID, resolved by the system so the same input works identically from the grid, the API and the CSV import of a week. The row MUST show identifier, title, state, priority and project.
- **FR-020**: Row resolution MUST only succeed for work items in the same workspace that the person is allowed to view (respecting project membership and guest visibility rules) and whose project has time tracking on. For any work item the person cannot view, the response MUST be indistinguishable from "not found" and MUST NOT reveal any of its details.
- **FR-021**: Row search MUST offer work items the person was assigned, created, commented on or logged time on in the last 30 days, limited to items they can still view.
- **FR-022**: Entering hours in a cell MUST create, update or (when cleared) delete the person's single "timesheet" entry for that work item and day; timer, manual, calendar and API entries for the same cell MUST be shown in the cell's total and left untouched by cell edits.
- **FR-023**: The system MUST support importing a week from CSV (work item reference, date, hours, description, billable), resolving work items with the same rules as FR-019/FR-020 and reporting per-line errors without importing invalid lines.
- **FR-024**: Submitting a week with zero hours MUST be allowed.

**Approval**

- **FR-025**: The approver of a week MUST be determined at submission as: the lead of the project with the most minutes in that week (ties: the project of the most recent entry); if that project has no lead, the workspace default approver; if none, all workspace admins.
- **FR-026**: A person MUST NOT be the approver of their own week. If routing selects the author, the system MUST fall through to the default approver, then to workspace admins; workspace admins MUST NOT approve their own week if any other workspace admin or the default approver exists. *(Added to protect payouts; see Assumptions.)*
- **FR-027**: The timesheet MUST show the approver the week would go to before submission ("Goes to: …").
- **FR-028**: Submitting MUST move the week from draft to submitted, record the approver and submission time, and notify the approver in-app and by email.
- **FR-029**: The author MUST be able to keep editing entries of a submitted week; such edits MUST be recorded in the week's activity.
- **FR-030**: The Approvals view MUST list, for the caller, the submitted weeks routed to them (all submitted weeks for workspace admins), each with person, total hours, billable hours and entries grouped by project. Nobody else MUST be able to view a week's approval card.
- **FR-031**: Approve and Reject MUST be available only to the week's approver and workspace admins (subject to FR-026), and only while the week is submitted. Approve selected MUST apply Approve to each selected week individually and report per-week results.
- **FR-032**: Approve MUST apply to the exact content the approver reviewed: if the week was changed after the approver loaded it, the approval MUST be refused and the card refreshed.
- **FR-033**: Approve MUST set the week and every entry in it to approved and record who approved and when, atomically with respect to entry writes, so no entry of an approved week can be created, changed or deleted after approval succeeds.
- **FR-034**: Reject MUST require a reason, return the week to draft, notify the author with the reason, and cause the approver to be recomputed on the next submission.
- **FR-035**: Approvers and the author MUST be able to comment on a submitted week.
- **FR-036**: Approved entries MUST NOT be created, edited or deleted through any path (grid, Time tab, timer stop, calendar conversion, CSV import, public API, on-behalf edits). Deleting a work item or project with approved time MUST be refused with a message pointing to the time.
- **FR-037**: Only workspace admins MUST be able to reopen an approved week (back to submitted), and only while no export that includes it has been marked as sent.
- **FR-038**: Submit, approve, reject, reopen and edits after submission MUST be recorded in the week's activity with actor and time.

**Rates**

- **FR-039**: Billing managers and workspace admins MUST be able to maintain, per person, a default bill rate and an optional cost rate with currency and effective-from date, plus optional per-project bill-rate overrides with effective-from dates.
- **FR-040**: Each entry MUST be valued using the rate effective on the entry's date (project override first, then the person's default).
- **FR-041**: The rate card, and any figure from which an individual's rate can be derived (value, cost, margin, amounts), MUST be visible only to billing managers and workspace admins.
- **FR-042**: Workspace admins MUST be able to grant and revoke the billing-manager flag per member; the change MUST take effect on the member's next request.

**Reports**

- **FR-043**: The system MUST provide three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports defined by date range, group-by (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-044**: Reports MUST include only time from projects the viewer is a member of; billing managers and workspace admins see all projects.
- **FR-045**: Reports MUST show Hours, Billable hours and Approved hours to every viewer, and Value, Cost and Margin only to billing managers and workspace admins.
- **FR-046**: Saved reports MUST be nameable and visible (as definitions) to everyone in the workspace; anyone in the workspace MUST be able to copy a link to a saved report. Opening a saved or shared report MUST always apply the opening viewer's own project scope and column visibility; results computed for one viewer MUST NEVER be shown to a viewer with different visibility.
- **FR-047**: Viewers with the same visibility opening the same report within a freshness window of at most 10 minutes MUST see identical figures, and the report MUST show the time the figures were computed. Entry changes need not appear in reports until the window elapses.
- **FR-048**: Built-in and saved reports MUST open within 1.5 s at the 95th percentile for workspaces with up to 2 million time entries.
- **FR-049**: Only the creator of a saved report and workspace admins MUST be able to rename, change or delete it.

**Exports**

- **FR-050**: Billing managers and workspace admins MUST be able to run a Billing export for one client or project and one calendar month, containing approved billable entries only, with date, person, work item, description, hours, bill rate and amount, as plain CSV or Xero-ready CSV.
- **FR-051**: Billing managers and workspace admins MUST be able to run a Payout export for one month listing approved hours per contractor × their effective cost rate. Amounts in different currencies MUST be kept separate (one section per currency).
- **FR-052**: Exports MUST read current data (not report results) and include approved entries only.
- **FR-053**: When the export file is ready, the requester MUST receive a time-limited download link; only billing managers and workspace admins of the workspace MUST be able to list or download exports.
- **FR-054**: Every export MUST record who ran it, when, its kind, period and scope; an export MUST be markable as sent, recording who and when.
- **FR-055**: Export cell values that spreadsheet applications could interpret as formulas MUST be neutralised.

**Calendar suggestions**

- **FR-056**: Each person MUST be able to connect at most one calendar feed (ICS address) per workspace, change it, and disconnect it. The address MUST be stored encrypted and never shown back in full — only its host.
- **FR-057**: Feeds MUST be synced every 15 minutes for people who opened their timesheet in the last 7 days, and on **Sync now**, limited to once per minute per feed.
- **FR-058**: Suggestions MUST be generated only for timed, busy events in the current and previous week; all-day events and events marked "free" MUST be ignored. Suggestions MUST be updated, not duplicated, on each sync, keyed by event and occurrence.
- **FR-059**: A suggestion whose event title or description contains a work-item identifier MUST be pre-filled with that work item only if the person can view it and its project has time tracking on.
- **FR-060**: Converting a suggestion MUST create an entry with source "calendar", subject to all entry rules (FR-002, FR-003, FR-015, FR-036). A converted suggestion MUST NOT be changed by later syncs.
- **FR-061**: Fetching a feed MUST only use http or https, MUST time out after 20 seconds, MUST stop reading after 5 MB, and MUST follow at most 5 redirects.
- **FR-062**: Before connecting to the feed host and to every redirect target, the system MUST verify the address it actually connects to is a public address, unless that host matches the workspace's "calendar servers on your network" list. Addresses that are loopback, link-local (including cloud metadata addresses), or belong to the Plane deployment's own infrastructure MUST never be fetched, whether or not listed. A redirect from a listed host MUST be re-checked like any other hop.
- **FR-063**: On Plane Cloud, the "calendar servers on your network" setting MUST NOT allow private, loopback or link-local addresses (customer networks are not reachable from Cloud); it is effective on self-managed instances, where the instance administrator MUST be able to disable it instance-wide.
- **FR-064**: The calendar panel MUST show the last successful sync time and, if the last attempt failed, the status (HTTP status or error name) and the first 2 KB of the response body or error, displayed as plain text only (never rendered as markup).
- **FR-065**: After 10 consecutive failed syncs, the feed MUST be paused and the person notified; reconnecting or Sync now resumes it.
- **FR-066**: Disconnecting MUST delete the stored address and all unconverted suggestions.
- **FR-067**: Workspace admins MUST be able to turn calendar suggestions off for the workspace; when off, no feeds are synced and no suggestions are shown.

**Settings & availability**

- **FR-068**: Workspace admins MUST be able to set the default approver, rounding increment (1, 5, 6 or 15 minutes; default 1), calendar suggestions on/off (default on) and the calendar servers on your network list. Week start is fixed to Monday.
- **FR-069**: Project admins MUST be able to set Time tracking on/off, Client name and Billable by default for their project.
- **FR-070**: An instance-level feature flag MUST control whether time tracking is available (on by default for self-managed from 1.14; on Cloud enabled per plan).
- **FR-071**: All monetary and rate data MUST be scoped to the workspace; nothing from one workspace may appear in another's reports, exports or Time tabs.

### Key Entities *(include if feature involves data)*

- **Time entry**: Time a person spent on a work item on a date. Duration in minutes, description, billable flag, source, approval status (open/approved, mirrors its week), belongs to one project, one work item and one timesheet; records who created it.
- **Timesheet (week)**: One person's week in a workspace. Week start (Monday), status (draft, submitted, approved), submission time, approver, approved by/at, reject reason, a version that changes on any edit to its entries (used to ensure approvers approve what they saw).
- **Timesheet row**: A work item pinned to a person's week even with no hours; ordering.
- **Running timer**: The single in-progress timer of a person in a workspace: work item and start time.
- **Calendar feed**: A person's encrypted ICS address and its host, last successful sync, last status, last response excerpt (≤ 2 KB), consecutive failure count, paused flag, last Sync now time.
- **Calendar suggestion**: An event occurrence from a feed (event id, occurrence id, start, end, title), optional pre-filled work item, and the entry it was converted into (if any).
- **Member rate**: A person's bill rate and optional cost rate in a currency from an effective-from date; optionally specific to one project (bill-rate override).
- **Workspace member (extended)**: Gains a billing-manager flag.
- **Project (extended)**: Gains client name and billable-by-default; reuses the existing time-tracking switch and project lead.
- **Workspace time-tracking settings**: Default approver, rounding increment, calendar suggestions switch, calendar servers on your network list.
- **Time report**: A saved, named report definition (date range, group-by, filters) with creator.
- **Time export**: A generated billing or payout file: kind, period, scope, file, who ran it and when, marked-as-sent by/at, and the weeks it covers.
- **Timesheet activity**: History of a week: submit, approve, reject (with reason), reopen, comments and edits after submission, with actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log time in under 10 seconds from a work item (timer stop or Log time), from the timesheet grid, or from a calendar suggestion, in moderated usability tests with design partners (90% of attempts).
- **SC-002**: In design-partner workspaces, at least 60% of time-tracking-enabled projects have at least one entry per week by the end of the beta.
- **SC-003**: Median time from week submission to approval is under 24 hours.
- **SC-004**: 100% of entries in billing and payout exports are approved entries, and their amounts match hours × effective rate exactly (verified by reconciliation tests).
- **SC-005**: Zero cases in which a person who is not a billing manager or workspace admin can obtain any rate, value, cost, margin or amount, through any screen, report, share link, export or API (verified by permission tests for every role).
- **SC-006**: Zero cases in which a person can see a work item, its time, or a project's report rows that they could not otherwise see (verified by permission tests for guests, members of other projects and other workspaces).
- **SC-007**: Built-in and saved reports open in under 1.5 s for 95% of opens in a workspace with 2 million entries, including 60 people opening the same report within 5 minutes.
- **SC-008**: People in the same Monday review opening the same saved report see identical figures in 100% of cases when they have the same visibility.
- **SC-009**: At least 50% of calendar suggestions shown to people with a connected feed are converted into entries or explicitly dismissed within the week (signal that suggestions are relevant).
- **SC-010**: Support tickets about unreadable calendar feeds can be self-diagnosed: fewer than 10% of feed failures lead to a support ticket during beta.
- **SC-011**: Zero entries of an approved week are changed after approval without a recorded reopen.

## Assumptions

Decisions made without stakeholder input (no one was available for clarification); each resolves an ambiguity or conflict in the PRD.

- **Value in the Time tab and reports is restricted to billing managers and workspace admins.** The PRD shows "value" to everyone who can open the work item (§5.1) and the Value column to every report viewer (§5.5), but Goal 4 and Petrel's requirement say rates "and anything that reveals them" are visible only to billing managers and admins. Value = hours × an individual's bill rate, so it reveals the rate; Goal 4 wins. Kestrel's leads who want to see live value can be made billing managers. This includes guests (client staff at Kestrel), who must never see internal rates.
- **Report results are never shared across viewers with different visibility.** The PRD caches results by report id for everyone (§7.5), but results depend on the viewer's project scope and money columns (FR-21). Sharing one cached result would leak other projects' hours and cost/margin. Freshness and identical figures are preserved among viewers with the same visibility (e.g. all leads with the same projects; all billing managers); the planning phase decides how results are scoped.
- **No self-approval.** Any workspace member can create a project and set themselves as its lead, so the PRD's routing rule would let a contractor approve their own payable hours. The author is skipped during routing (FR-026).
- **Approval covers what was reviewed.** Because submitted weeks stay editable (a deliberate PRD choice), approval is refused if the week changed after the approver loaded it, and approval and entry writes are mutually exclusive, so nothing changes in a week after it is approved.
- **Calendar fetches are protected against reaching internal systems.** The excerpt shown to the person means any fetched content is visible to them, so every connection (including redirect hops and the actual connected address, not just the first lookup) is checked; loopback, link-local/metadata and Plane-infrastructure addresses are always blocked; the private-network list only applies on self-managed instances and can be disabled by the instance admin. Excerpts are shown as plain text.
- **Row resolution respects visibility.** Pasted links, identifiers and IDs resolve only to work items the person can view in the same workspace; otherwise "not found". This applies equally to the API and CSV import.
- **Project admins log on behalf of current project members only**, and only on that project's work items.
- **Payout currencies**: one export file with a separate section per currency (PRD open question 3); amounts are never converted or summed across currencies.
- **Timer across browsers**: the timer is server-side; the latest start/stop action wins and other open tabs update when they next sync (PRD open question 1).
- **Non-billable reason picklist, non-Monday week start, and logged time on cycle/module charts** are out of scope for v1 (PRD open questions 2, 4, 5).
- **Rounding** rounds up to the next increment with a minimum of one increment and applies to timer-proposed durations only; typed durations are stored as entered.
- **Week of an entry** is determined by its calendar date; the person's timezone (from their profile) determines "today" and the default week.
- **Comments** on submitted weeks are stored in the week's activity and notify the other party.
- **Who is a contractor** for the payout export: anyone with a cost rate on the rate card in the month; employees are excluded simply by having no cost rate (payroll is a non-goal).
- **Notifications** reuse Plane's existing in-app and email notification channels and respect people's existing notification preferences.
- **Feature availability on Cloud** follows existing plan gating; self-managed and Cloud behave the same except for FR-063.
- **Existing behaviour reused**: project membership and roles, guest visibility rules, project lead, the project time-tracking switch, work-item activity, file storage and emailed download links.
- **Out of scope** (PRD non-goals): invoicing, payments, tax, employee payroll, automatic time capture, estimate rework, writing to calendars.
