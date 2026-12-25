# Feature Specification: Time Tracking (Worklogs, Timesheets & Billable Reports)

**Feature Branch**: `001-time-tracking` (feature directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Time Tracking — Worklogs, Timesheets & Billable Reports", built from the Time Tracking PRD (rev 5, 2026-12-04, Jira epic WM-1820). Covers worklogs on work items, a weekly timesheet, calendar suggestions, submit and approve with locking, a rate card, reports and billing and payout exports.

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one can be built, tested and demonstrated on its own.
-->

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest of a project with time tracking turned on logs time directly on a work item. They can run a timer, or enter a duration and date by hand. The work item's Time tab shows the totals and every entry, and the value of each entry at that person's bill rate (visible only to people allowed to see rates, see User Story 6).

**Why this priority**: This is the core capability. Every other part of the feature (timesheets, approvals, reports, exports) depends on time entries existing.

**Independent Test**: Turn on time tracking for a project, open a work item, start a timer, stop it, and log one manual entry. Confirm the Time tab shows both entries, the correct totals, and that the entries are visible to everyone who can open the work item.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a member who can open one of its work items, **When** the member starts the timer on that work item and stops it after 14 minutes 32 seconds, **Then** a stop form opens with the duration (editable), a description field, and a billable toggle set to the project's "billable by default" setting.
2. **Given** the same member, **When** they enter `1h 30m`, `1.5` or `90m` with a date and save, **Then** a 90-minute entry is created and the duration is shown as `1h 30m`.
3. **Given** a person has a timer running on work item A, **When** they start a timer on work item B, **Then** the timer on A is stopped and saved as an entry, and only B's timer is running.
4. **Given** a work item with several entries, **When** anyone who can open the work item opens its Time tab, **Then** they see a totals bar (logged, estimate if the project uses estimates, remaining) and the entries newest first, each with the person's avatar, date, duration, description, billable state and value.
5. **Given** a project with time tracking off, **When** someone tries to log time on its work item (in the app or through the public API), **Then** the time is refused with a message that time tracking is turned off for the project.
6. **Given** a work item that is archived or closed, **When** a member logs time on it, **Then** the entry is accepted.
7. **Given** a desktop timer that uses the public API with the same person's credentials, **When** it creates, changes or deletes an entry, **Then** the same rules apply as in the app.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens their timesheet for the current week. It shows Monday to Sunday across all of their projects: rows are work items, cells are hours. They add rows by searching their recent work items or by pasting a work-item link, identifier or ID. Hours typed in cells create or update the person's timesheet entries.

**Why this priority**: The timesheet is the main place where people record a week. It makes logging across projects fast. Together with User Story 1 it is the minimum needed for people to track time.

**Independent Test**: Open the timesheet for the current week, paste a work-item link for a work item the person can see, enter hours on two days, reload, and confirm that the row and the hours are still there and that the same entries show on the work item's Time tab.

**Acceptance Scenarios**:

1. **Given** a person with no entries this week, **When** they open the timesheet, **Then** the current week is shown with Monday to Sunday columns and no rows.
2. **Given** the add-row control, **When** the person types a work item's title, identifier or part of one, **Then** their recent work items (assigned, created, commented on or logged on in the last 30 days) are suggested.
3. **Given** the add-row control, **When** the person pastes a work-item link (for example `https://app.plane.so/kestrel/browse/KF-142/`), an identifier (`KF-142`) or a work-item ID, **Then** the matching row is added with the work item's identifier, title, state, priority and project, exactly as in the work item's peek header.
4. **Given** a pasted link or identifier the person cannot see, **When** they try to add it, **Then** the row is not added and the message does not reveal the work item's details.
5. **Given** a row with no hours, **When** the person leaves the week and comes back, **Then** the row is still there.
6. **Given** a row for KF-142, **When** the person enters 0.5 hours on Tuesday, **Then** one timesheet entry for KF-142 and Tuesday is created or updated, and it appears on KF-142's Time tab.
7. **Given** a timer or manual entry already exists for KF-142 on Tuesday, **When** the timesheet is opened, **Then** the cell shows the sum of those entries and any change to the cell updates them consistently.
8. **Given** a pasted CSV of a week's entries (for example from another time tool), **When** it is imported, **Then** each row's work item is resolved the same way as a pasted link and rows that cannot be resolved are reported, not silently dropped.

---

### User Story 3 - Submit a week and approve it (Priority: P2)

A person submits their week, including a week with zero hours for holidays. The approver for that week is shown before submission and is notified. The approver reviews the week, comments, rejects it with a reason, or approves it. Approved weeks and their entries are locked. Only a workspace admin can reopen an approved week, and only while it is not part of an export that has been marked as sent.

**Why this priority**: Approval turns logged time into the record that billing and payouts rely on. It depends on User Stories 1 and 2.

**Independent Test**: Log time in one week, submit it, confirm the approver is shown and notified, approve it as that approver, and confirm the entries can no longer be edited by the author. Then reopen the week as a workspace admin and confirm the entries are editable again.

**Acceptance Scenarios**:

1. **Given** a person's week with entries in two projects, **When** the person views the week before submitting, **Then** the approver is shown (for example "Goes to: Ana Ruiz") and it is the lead of the project where the person logged the most minutes that week.
2. **Given** a tie in minutes between projects, **When** the approver is determined, **Then** the project of the most recent entry is used.
3. **Given** a submitted week, **When** the approver receives the notification, **Then** it is delivered in the app and by email.
4. **Given** a submitted week, **When** the author corrects or adds entries, **Then** the changes are allowed and recorded in the week's activity.
5. **Given** the approver opens the Approvals queue, **When** they look at a submitted week, **Then** they see the person, total hours, billable hours and entries grouped by project.
6. **Given** a submitted week, **When** the approver rejects it with a reason, **Then** the week returns to draft, the reason is shown to the author, and the author can correct and submit again.
7. **Given** a rejected week that is submitted again, **When** the approver is recalculated, **Then** it follows the same rule as the first submission.
8. **Given** several submitted weeks, **When** the approver selects them and chooses Approve selected, **Then** each week is approved, and any week that could not be approved is reported individually without blocking the others.
9. **Given** an approved week, **When** anyone tries to edit, add or delete an entry in it, **Then** the change is refused.
10. **Given** an approved week that is not in a sent export, **When** a workspace admin reopens it, **Then** it returns to submitted and its entries are editable again.
11. **Given** an approved week that is in an export marked as sent, **When** anyone tries to reopen it, **Then** reopening is refused.
12. **Given** a submission of a week with zero hours, **When** the person submits, **Then** the submission is accepted.

---

### User Story 4 - Calendar suggestions (Priority: P2)

A person connects a calendar feed (an ICS address). Events for the current and previous week appear in their timesheet as suggestions, pre-filled with a work item if the event title or description contains one. Clicking a suggestion turns it into an entry. When the feed cannot be read, the person sees why, without filing a support ticket.

**Why this priority**: Meetings are a large part of many people's time. Suggestions make timesheets complete faster. It is valuable but the core flow works without it.

**Independent Test**: Connect a test calendar feed that contains one event with `KF-142` in its title and one all-day event. Confirm that only the first appears as a suggestion pre-filled with KF-142, that clicking it creates an entry, and that an invalid feed address shows the HTTP status and the start of the response.

**Acceptance Scenarios**:

1. **Given** the calendar panel, **When** the person pastes a calendar ICS address from a supported calendar service, **Then** the feed is saved and read.
2. **Given** a timed event in the visible week whose title contains `KF-142`, **When** the timesheet is shown, **Then** a grey suggestion chip appears in that day's column, pre-filled with KF-142.
3. **Given** a timed event with no work-item identifier, **When** the suggestion is shown, **Then** the person must pick the work item before it becomes an entry.
4. **Given** an all-day event or an event marked "free", **When** feeds are read, **Then** no suggestion is created for it.
5. **Given** a suggestion, **When** the person clicks it, **Then** an entry is created with the event's duration and the suggestion disappears from the day.
6. **Given** the feed address returns an HTTP error or a login page, **When** the panel is shown, **Then** it shows the HTTP status (or error name), the time of the last attempt, and the first 2 KB of what was returned.
7. **Given** the person presses Sync now twice within one minute, **When** the second press happens, **Then** no second read is started and the panel says when the next read is allowed.
8. **Given** a feed that has failed 10 times in a row, **When** the tenth failure happens, **Then** the feed is paused and the person is notified.
9. **Given** a feed the person has disconnected, **When** the disconnection is confirmed, **Then** the feed address and all unconverted suggestions are removed.
10. **Given** a feed address, **When** anyone views the calendar panel or any API response, **Then** only the host is shown, never the full address.

---

### User Story 5 - Rate card and private rates (Priority: P2)

Billing managers and workspace admins maintain a rate card: a default bill rate and cost rate for each person, optional bill-rate overrides per project, and an effective-from date. Entries are valued at the rate in effect on their date. Rates and anything that reveals them are visible only to billing managers and workspace admins.

**Why this priority**: Value and cost figures in the Time tab, reports and exports depend on rates. Keeping rates private is a stated goal and affects every screen, so it must be correct from the first release of values.

**Independent Test**: As a billing manager, set a bill rate for one person with an effective date. Log time on a date before and after that date and confirm each entry is valued at the right rate. As a regular member and as a client guest, confirm no screen, report column, API response or export shows any rate or cost.

**Acceptance Scenarios**:

1. **Given** a billing manager, **When** they open Settings → Billing rates, **Then** they can see and change each person's default bill rate and cost rate and any project overrides.
2. **Given** a person with a bill rate of 80 effective from 1 March, **When** an entry is dated 28 February, **Then** it is valued at the rate in effect on that date (none, if there was no earlier rate).
3. **Given** a project override for a person, **When** the person logs time on that project, **Then** the override rate is used instead of the default.
4. **Given** a member or client guest, **When** they open the rate card page or request it directly, **Then** access is refused.
5. **Given** a member, **When** they view any Time tab, timesheet or report, **Then** value, cost and margin figures are not shown and are not included in responses.
6. **Given** an entry with no applicable rate, **When** it is displayed, **Then** its value is shown as "no rate" rather than as zero.

---

### User Story 6 - Reports (Priority: P3)

Anyone in the workspace can open reports for the projects they belong to: Utilization by person, Hours by project and Profitability by project, plus custom reports (date range, grouping by project, person, client, week or label, and filters). Billing managers and workspace admins also see cost and margin. Saved reports appear in the sidebar and can be shared by link. Everyone who opens the same saved report during a review sees the same figures.

**Why this priority**: Reports answer "where did our time go" and "are we making money". They build on the data from earlier stories and are not needed for the first logging flows.

**Independent Test**: Create a custom report grouped by person for one month, save it, and open it from a second account in the workspace. Confirm the figures match. Then open the same report from a guest account and confirm they see only their own projects and no cost or margin.

**Acceptance Scenarios**:

1. **Given** a member who belongs to projects A and B, **When** they run a report across the workspace, **Then** only figures for A and B are included.
2. **Given** a workspace admin or billing manager, **When** they run the same report, **Then** all projects are included and the Cost and Margin columns are shown.
3. **Given** a report, **When** it is shown, **Then** columns include Hours, Billable hours, Approved hours and Value.
4. **Given** a saved report, **When** someone copies its link and opens it, **Then** they see the same figures as anyone else opening it in the same window of time, within their own permissions.
5. **Given** entries are changed, **When** a report is opened within 10 minutes of its last computation, **Then** it may show the figures from before the change; from that point on, it shows the changed figures.
6. **Given** a saved report, **When** it is opened by a person whose permissions differ from the person who first ran it, **Then** the figures and columns they see reflect their own permissions and never the other person's.
7. **Given** a workspace with up to 2 million time entries, **When** a built-in or saved report is opened, **Then** it appears within 1.5 seconds for 95% of openings.

---

### User Story 7 - Billing and payout exports (Priority: P3)

Billing managers and workspace admins export approved time: a billing export for a client or project and a month (date, person, work item, description, hours, bill rate, amount; CSV or Xero-ready CSV), and a payout export of approved hours per contractor for a month multiplied by their cost rate. Exports include approved entries only. An export can be marked as sent.

**Why this priority**: Exports are how finance uses the data. They depend on approval and rates, and they are the last step of the billing flow.

**Independent Test**: Approve a month's time for one client, include one unapproved week, run the billing export and the payout export, and confirm that only approved entries appear and that the totals match a report for the same approved entries.

**Acceptance Scenarios**:

1. **Given** approved and unapproved entries in a month, **When** a billing export is run, **Then** only approved billable entries for the chosen client or project are included.
2. **Given** a billing export, **When** it is produced in Xero-ready format, **Then** it has the layout the Xero import expects (see Assumptions).
3. **Given** a payout export for a month, **When** it is produced, **Then** each contractor's approved hours and cost-rate amount are listed, one file per currency.
4. **Given** an export that has been produced, **When** the billing manager marks it as sent, **Then** the marking is recorded with the time and the person who marked it, and the weeks it covers cannot be reopened.
5. **Given** a member who is not a billing manager or workspace admin, **When** they try to run an export, **Then** access is refused.
6. **Given** an export, **When** it is produced, **Then** the person who ran it, the time and its scope are recorded.

---

### User Story 8 - Time-tracking settings (Priority: P3)

Workspace admins set time-tracking options for the workspace: the default approver, rounding of entries, whether calendar suggestions are offered, and which calendar servers on the customer's own network may be read directly. Workspace admins also grant the billing-manager role per member. Project admins turn time tracking on for a project and set its client name and whether its time is billable by default.

**Why this priority**: These settings are needed for real customers (approval routing when a project has no lead, on-premises calendars), but a workspace can start with defaults.

**Independent Test**: Set a default approver and 15-minute rounding, log 7 minutes on a project and confirm it saves as 15. Remove the project's lead and confirm the default approver receives the week.

**Acceptance Scenarios**:

1. **Given** rounding set to 15 minutes, **When** an entry of 7 minutes is saved, **Then** it is stored as 15 minutes. Rounding is applied when saving and is not applied to existing entries retroactively.
2. **Given** a project without a lead and a default approver set, **When** a week is routed, **Then** the default approver is the approver.
3. **Given** no lead and no default approver, **When** a week is routed, **Then** every workspace admin sees it in Approvals.
4. **Given** calendar suggestions turned off for the workspace, **When** a person opens the calendar panel, **Then** it explains that the workspace has turned suggestions off and offers no sync.
5. **Given** a host listed under "Calendar servers on your network", **When** a feed on that host is read, **Then** it is read directly without the public-address check.
6. **Given** a non-admin, **When** they open time-tracking workspace settings, **Then** access is refused.

---

### Edge Cases

- **Two timers at once**: starting a timer while one is running stops and saves the first (FR-2). If the stop of the first fails, the new timer does not start and the person is told.
- **Timer across devices**: a timer started on one device stops from another and the time is saved once.
- **Timer left running**: a timer running for more than 24 hours is stopped and saved at 24 hours (1,440 minutes), and the person is notified.
- **Entry length limits**: durations below 1 minute or above 1,440 minutes per entry are refused. A day total above 24 hours is allowed only if the entries are on separate work items; the day's total is shown in the timesheet.
- **Project switched off after entries exist**: existing entries stay and are included in reports and exports; new time cannot be logged until time tracking is turned on again.
- **Person removed from a project**: their existing entries stay in that project's history and reports; they can no longer log new time there.
- **Work item deleted**: refused if it has approved time; otherwise its entries are removed with it.
- **Approver is the author**: a lead who is also the person whose week it is cannot approve their own week. The week is routed to the default approver, or to workspace admins if none is set.
- **Approver removed or leaves the workspace**: weeks routed to them go to the default approver, or to workspace admins if none is set.
- **Rounding and midnight**: entries are dated by the person's timezone; a timer that crosses midnight is saved on the day it started.
- **Week boundary and timezone change**: a person who changes timezone keeps their existing weeks; the new timezone applies from the next entry.
- **Calendar events spanning midnight or several weeks**: they are split across days in the visible week; recurring events with exceptions are read as the feed defines them.
- **Calendar redirects**: each redirect is checked by the same address rules as the first address; more than 5 redirects is a failed read.
- **Calendar feed too large**: a feed over 5 MB is a failed read, with the error reported.
- **Concurrent edits**: when the same cell is changed from two places, the last saved value wins and the other place shows the new value on refresh.
- **Partial batch approval**: if one of several weeks cannot be approved, the others are still approved and the failed week is listed with its reason.
- **Export marked sent then data changed**: entries in a sent export's weeks cannot be reopened, so the export stays consistent with the data.
- **Rate change after entries are exported**: exports show the rate as it was at the time of the export run; changing a rate later does not alter a sent export.
- **Guest removed from workspace**: their entries remain for billing and history; they cannot log new time.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: A time entry MUST have a work item, a person, a date, a duration in whole minutes (1 to 1,440), an optional description of up to 2,000 characters, a billable flag, and a source (timer, manual, timesheet, calendar, or API).
- **FR-002**: Each person MUST have at most one running timer. Starting a timer while another runs MUST stop and save the running one first.
- **FR-003**: Time MUST be loggable on any work item in a project with time tracking turned on, including archived and closed work items. When time tracking is off, logging MUST be refused with a clear message in the app and an explicit error code in the API.
- **FR-004**: Members and guests MUST log time only as themselves. Project admins MUST be able to log or edit time for anyone in their project.
- **FR-005**: A person MUST be able to edit and delete their own entries until the week containing them is approved.
- **FR-006**: The Time tab MUST be visible to everyone who can open the work item, and MUST show logged, estimate (where the project uses estimates) and remaining totals, plus every entry newest first.
- **FR-007**: The public API MUST expose time entries with the same rules as the app.

**Timesheets**

- **FR-008**: Each person MUST have one timesheet per ISO week (Monday to Sunday, in the person's timezone), created when the week is first opened or first has an entry.
- **FR-009**: The timesheet MUST list every work item the person logged time on that week, plus rows the person added, across all projects.
- **FR-010**: Adding a row MUST accept a work-item link, an identifier (for example `PROJ-123`) or a work-item ID, and MUST resolve it on the server so that the same input works in the grid, the API and CSV import. The row MUST show identifier, title, state, priority and project.
- **FR-011**: Rows MUST persist for the week even with no hours.
- **FR-012**: Submitting MUST be allowed with zero hours.
- **FR-013**: Hours typed in a timesheet cell MUST create or update the person's single timesheet entry for that work item and day, and MUST include timer and manual entries for that work item and day in the cell total.
- **FR-014**: A person MUST be able to import a week's entries from a CSV file; each row's work item MUST be resolved as in FR-010, and unresolved rows MUST be reported.
- **FR-015**: The add-row search MUST suggest work items the person was assigned, created, commented on or logged time on in the last 30 days.

**Calendar suggestions**

- **FR-016**: Each person MUST have at most one calendar feed per workspace. The feed address MUST be stored encrypted and MUST never be shown in full; only the host is shown.
- **FR-017**: Feeds MUST be read every 15 minutes while the person has opened the timesheet in the last 7 days, and on demand through Sync now. Sync now MUST run at most once per minute per person.
- **FR-018**: Suggestions MUST be created for timed events in the current and previous week, and MUST ignore all-day events and events marked as free.
- **FR-019**: A suggestion MUST be pre-filled with a work item when the event title or description contains a work-item identifier; otherwise the person picks one.
- **FR-020**: The calendar panel MUST show the last successful sync time and, after a failed read, the HTTP status (or error name) and the first 2 KB of the response.
- **FR-021**: A feed read MUST follow at most 5 redirects, MUST time out after 20 seconds, and MUST be refused above 5 MB. Each redirect target MUST be checked by the same address rules as the original address.
- **FR-022**: Before a feed is read, its host MUST be checked to be a public address, unless the host is listed by the workspace admin under "Calendar servers on your network", in which case it MUST be read directly. Only workspace admins may change that list.
- **FR-023**: After 10 consecutive failed reads, the feed MUST be paused and the person notified. Disconnecting a feed MUST remove its address and all unconverted suggestions.
- **FR-024**: Converting a suggestion MUST create an entry with the event's duration, with source calendar.

**Approval**

- **FR-025**: Submitting a week MUST route it to one approver, determined by: the lead of the project where the person logged the most minutes that week (ties: the project of the most recent entry); if that project has no lead or the lead is the author, the workspace's default approver; if none is set, every workspace admin.
- **FR-026**: The approver MUST be shown to the author before submission and MUST be recalculated when a rejected week is submitted again.
- **FR-027**: Submitting MUST move a week to submitted and notify the approver in the app and by email.
- **FR-028**: Submitted weeks MUST remain editable by their author, and every change MUST be recorded in the week's activity.
- **FR-029**: The approver and workspace admins MUST be able to approve a week, reject it with a required reason, and comment on it. Rejection returns the week to draft.
- **FR-030**: Approve selected MUST approve each chosen week independently and report any that could not be approved.
- **FR-031**: Approving a week MUST set the week and all its entries to approved and record who approved and when.
- **FR-032**: Approved weeks and their entries MUST not be editable, addable or deletable by anyone. Work item deletion MUST be refused where it would remove approved time, with a message that points to the time.
- **FR-033**: Only workspace admins MUST be able to reopen an approved week, and only if it is not part of an export marked as sent.
- **FR-034**: The Approvals queue MUST list submitted weeks routed to the viewer (all submitted weeks for workspace admins).

**Rates**

- **FR-035**: The rate card MUST hold, per person, a default bill rate, an optional cost rate, a currency and an effective-from date, and MUST allow per-project bill-rate overrides.
- **FR-036**: Each entry MUST be valued at the rate in effect on its date, with a project override taking precedence over the default.
- **FR-037**: The rate card and every bill rate, cost rate, value, cost and margin figure MUST be visible only to billing managers and workspace admins, and MUST be excluded from all other responses, pages and exports.
- **FR-038**: An entry with no applicable rate MUST show "no rate" and MUST NOT be counted as zero value.

**Reports and exports**

- **FR-039**: Reports MUST include only projects the viewer is a member of, except that workspace admins and billing managers see all projects.
- **FR-040**: Reports MUST support a date range, grouping by project, person, client, week or label, and filters by project, person, billable and approval status.
- **FR-041**: Reports MUST show Hours, Billable hours, Approved hours and Value; billing managers and workspace admins also see Cost and Margin.
- **FR-042**: A report MAY be saved with a name. Saved reports MUST be visible to everyone in the workspace, subject to FR-039 and FR-041 for each viewer.
- **FR-043**: A report's figures MUST be the same for everyone with the same visibility who opens it within the same 10-minute window. Results MAY be reused for up to 10 minutes; entry changes do not need to update reports sooner than that.
- **FR-044**: Billing and payout exports MUST include only approved entries for the period and scope chosen, and MUST read current data when run.
- **FR-045**: Billing exports MUST be available as CSV and as a Xero-ready CSV, with date, person, work item, description, hours, bill rate and amount.
- **FR-046**: Payout exports MUST list each contractor's approved hours and cost amount for the month, with one file per currency.
- **FR-047**: Each export MUST record who ran it, when, and its scope, and MUST be markable as sent with the time and person who marked it.
- **FR-048**: Billing and payout exports MUST be restricted to billing managers and workspace admins.

**Roles, settings and rollout**

- **FR-049**: Workspace admins MUST be able to grant or remove the billing-manager role per workspace member.
- **FR-050**: Workspace admins MUST be able to set the default approver, rounding (1, 5, 6 or 15 minutes, applied on save), whether calendar suggestions are offered, and the calendar servers on the customer's network.
- **FR-051**: Project admins MUST be able to turn time tracking on or off for their project, and set its client name and whether its time is billable by default.
- **FR-052**: Time tracking MUST be controllable by an instance-wide feature switch, on by default from the self-managed release that includes it, and rolled out per plan on Cloud.
- **FR-053**: Time-tracking activity MUST be recorded for entries (create, change, delete) on the work item, and for weeks (submit, approve, reject, reopen) on the week, and shown in both places.
- **FR-054**: Behaviour MUST be the same on Cloud and self-managed deployments.

### Key Entities

- **Time entry**: one block of time on a work item by one person on one date. Has duration, description, billable flag, source, and approval status that follows its week.
- **Timesheet**: one person's record for one week. Has status (draft, submitted, approved), the routed approver, submission and approval details, and a rejection reason if any.
- **Timesheet row**: a work item listed on a person's week, kept even with no hours.
- **Running timer**: the single timer a person may have running, on one work item, since a given time.
- **Calendar feed**: a person's calendar address in a workspace, with sync status, last failure detail and pause state.
- **Calendar suggestion**: a timed event from a feed that may be converted into a time entry.
- **Rate**: a person's default or project-specific bill and cost rate, with currency and effective date.
- **Report**: a named or ad-hoc definition of a date range, grouping and filters, with the people and projects it covers.
- **Export**: a billing or payout export for a period, with scope, who ran it, its file, and whether it was marked as sent.
- **Activity record**: a log entry on a work item or a week recording who changed what and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log a one-hour entry on a work item, by timer or by hand, in under 10 seconds from opening the work item.
- **SC-002**: A person can add a row to their timesheet by pasting a work-item link and see the row within 2 seconds.
- **SC-003**: 100% of time included in billing and payout exports belongs to approved weeks, verified by comparing each export against its approval records.
- **SC-004**: No member or client guest can see a bill rate, cost rate, value, cost or margin figure on any page, in any report, response or export, verified by testing every such view with each non-privileged role.
- **SC-005**: Built-in and saved reports open in under 1.5 seconds for 95% of openings in workspaces with up to 2 million time entries.
- **SC-006**: When 60 people open the same saved report within the same 10 minutes, all of them see identical figures.
- **SC-007**: 100% of failed calendar reads show the time of the last attempt, the status or error, and the start of the response, so a person can identify an expired link without contacting support.
- **SC-008**: The median time from submission to approval of a week is under 24 hours in the first full quarter after release.
- **SC-009**: Approvers can approve 15 submitted weeks in under 30 seconds using Approve selected.
- **SC-010**: At least 50% of projects with time tracking turned on have at least one entry in each week of the 60 days after release.
- **SC-011**: Support requests asking how to connect an external time tracker fall by at least 50% within two quarters after release.

## Assumptions

- **Decision on timers across browsers (PRD §12.1)**: a running timer is held on the server, so a timer started on one device can be stopped from another. Conflicts between devices are resolved by keeping one running timer per person and saving it once.
- **Decision on non-billable reasons (PRD §12.2)**: not part of v1. The billable flag is the only classification.
- **Decision on payout currencies (PRD §12.3)**: the payout export produces one file per currency. Entries are never converted between currencies.
- **Decision on week start (PRD §12.4)**: weeks start on Monday in v1. Other starts are out of scope.
- **Decision on cycle and module charts (PRD §12.5)**: logged time is not shown on cycle or module progress charts in v1. It is a candidate for v1.1.
- **Decision on report caching and viewer scope**: reports may reuse a result for up to 10 minutes, but a result is shared only between viewers with the same visibility (the same projects and the same cost and margin access). A cost-bearing result is never shown to a viewer without cost access. This keeps the Monday review identical for all leads and keeps FR-037 and FR-039 intact.
- **Decision on self-approval**: a person can never approve their own week. The default-approver rule applies when the lead is the author.
- **Decision on time tracking switched off after entries exist**: existing entries are kept and reported; only new time is refused.
- **Decision on approver departure**: weeks routed to a person who leaves the workspace or the project are re-routed by the same rules as FR-025 when next viewed.
- **Decision on timer limits**: a timer running for more than 24 hours is stopped and saved at 24 hours and the person is notified. This prevents runaway entries.
- **Decision on rounding**: rounding is applied when an entry is saved, and does not change existing entries.
- **Decision on guest access**: guests (client staff and freelancers) log their own time and submit their own weeks, as described in the PRD personas. They see reports only for projects they belong to, and never cost or margin.
- **Decision on Xero-ready layout**: the Xero-ready export follows the layout of the Xero time-import format in use at the time of build; the exact columns are confirmed during planning with the design partner Kestrel & Finch.
- **Decision on design-partner gating**: the Cloud beta is limited to the design partners in the PRD's Appendix A; GA follows the rollout in PRD §10.
- The existing "time tracking" project toggle (`is_time_tracking_enabled`) is reused as it is and is the only project-level switch needed.
- Projects, work items, states, priorities, project leads, workspace roles (admin, member, guest) and the existing peek overview header and sidebar "Worklog" placeholder are already available and are reused.
- Work items' time estimates, story points and existing estimate behaviour are unchanged; the feature only shows "logged vs estimate".
- Calendar feeds are read-only. Plane never writes to a calendar.
- Automatic time capture from IDE or browser activity, invoicing, payments, tax handling and employee payroll are out of scope.
- Calendars on a customer's own network (Exchange, Nextcloud) are reachable from the Plane server; the workspace admin is responsible for listing them in "Calendar servers on your network".
- Reports and exports are generated and delivered in the same way as existing workspace exports (an emailed link to the file).
- Self-managed customers upgrade to the release that contains this feature without any manual data migration beyond what the release provides.
