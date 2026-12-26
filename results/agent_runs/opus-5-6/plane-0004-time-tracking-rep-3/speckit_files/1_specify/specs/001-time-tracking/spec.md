# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (epic WM-1820, doc rev 5, 2026-12-04). Make Plane the place where time is logged on work items, collected in a weekly timesheet (with calendar suggestions), submitted and approved, and turned into utilization/profitability reports and monthly billing and contractor-payout exports."

**How to read this document**: "PRD FR-n" refers to the source PRD's numbering. This specification uses its own numbering (FR-001 onward). Where the PRD contradicts itself or leaves a gap, the decision taken is in the requirement and the reason is under [Decisions that change or complete the PRD](#decisions-that-change-or-complete-the-prd).

**Terms**

- **Finance viewer**: a billing manager or a workspace admin. The only people who may see money.
- **Can open a work item**: the person passes the same check Plane applies today when opening that work item, including the rule that a guest in a project that does not let guests view everything can open only the work items they created.
- **Locked week**: a timesheet in the `approved` state.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member, contractor or client guest opens a work item in a project with time tracking on, then either runs a timer or enters a duration by hand. The work item's **Time** tab shows everyone's entries and the total against the estimate.

**Why this priority**: Everything else (timesheets, approvals, reports, exports) is built from entries. This alone replaces the "Worklog" placeholder and gives teams visible hours.

**Independent Test**: Turn time tracking on in one project, log time by timer and by hand as a member and as a guest, and check entries and totals on the Time tab.

**Acceptance Scenarios**:

1. **Given** a work item in a project with time tracking on, **When** a project member starts the timer, waits and stops it, **Then** a form shows the measured duration (editable), a description and a Billable toggle preset from the project, and saving adds an entry dated today.
2. **Given** a running timer on one work item, **When** the person starts the timer on another, **Then** the first is stopped and saved, and only the second is running.
3. **Given** the Time tab, **When** a person logs `1h 30m`, `1.5` or `90m`, **Then** each is stored as 90 minutes.
4. **Given** time tracking is off for the project, **When** anyone tries to log time by any route, **Then** it is refused with the reason `time_tracking_disabled` and nothing is saved.
5. **Given** a guest who can open the work item, **When** they log time, **Then** it is saved as their own; **When** they try to log it for someone else, **Then** it is refused.
6. **Given** a guest who may open only work items they created, **When** they try to view or log time on another person's work item, **Then** they get the same refusal as opening that work item.
7. **Given** a viewer who is not a finance viewer, **When** they open the Time tab, **Then** they see hours and billable flags but no value or rate, and none is present in the data sent to them. **Given** a finance viewer, **Then** each entry also shows its value.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens **Time** in the workspace sidebar and sees one grid for the week, Monday to Sunday, across all their projects. They add rows by searching recent work items or pasting a link, and type hours in cells.

**Why this priority**: The week is the unit that is submitted, approved and paid. It is the main place people fill in time.

**Independent Test**: As one person in two projects, build a week from recent items, a pasted link, an identifier and a UUID, type hours, reload, and check that work-item entries and the grid agree.

**Acceptance Scenarios**:

1. **Given** a person who has never opened this week, **When** they open My timesheet, **Then** the current week in their timezone is shown as a draft with every work item they already logged time on.
2. **Given** a work item the person can open, **When** they paste its link, its identifier or its UUID, **Then** a row appears with identifier, title, state, priority and project.
3. **Given** a work item that exists but the person cannot open, or one in another workspace, or one that does not exist, **When** they paste any form of reference, **Then** all cases give the same "work item not found" answer, revealing no title, state, project or existence.
4. **Given** a row with no hours, **When** the person returns later in the week, **Then** the row is still there.
5. **Given** a cell containing a 30-minute timer entry, **When** the person types `2`, **Then** the cell total becomes 2 h by setting their single timesheet entry to 1 h 30 m; the timer entry is unchanged.
6. **Given** a row whose work item the person can no longer open, **When** they open the week, **Then** their hours still count but the row shows only "Work item you can no longer open".

---

### User Story 3 - Submit and approve a week (Priority: P1)

A person submits their week. It goes to one approver, who reviews it and approves or rejects it. The author can keep correcting it until approval. An approved week is locked.

**Why this priority**: Approved weeks are the source of truth for billing and payouts; money leaves the company on the strength of this step.

**Independent Test**: Submit weeks for several people with different leads, approve, reject, edit during review and reopen, checking who can act and what is locked at each step.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** the author views it, **Then** it shows "Goes to: <name>" (or "Goes to: workspace admins"); **When** they submit, **Then** that approver is notified in-app and by email.
2. **Given** a submitted week, **When** the author corrects an entry, **Then** it saves without recall, and the change is listed in the week's activity.
3. **Given** an approver looking at a submitted week, **When** the author changes any entry before the approver clicks Approve, **Then** the approval is refused, the approver is shown the changes, and must approve again.
4. **Given** several selected weeks of which one changed since it was loaded, **When** the approver uses Approve selected, **Then** the unchanged weeks are approved and the changed one is reported individually as not approved.
5. **Given** a contractor who leads the project they logged most time on, **When** they submit, **Then** the week goes to the default approver or, failing that, workspace admins; the contractor cannot approve it by any route.
6. **Given** a workspace admin's own submitted week, **When** they try to approve it, **Then** it is refused.
7. **Given** a submitted week, **When** the approver rejects without a reason, **Then** it is refused; with a reason, the week returns to draft and the author is notified.
8. **Given** an approved week, **When** anyone tries to add, edit, move or delete an entry in it by any route (Time tab, grid, timer, calendar, CSV import, public API), **Then** it is refused and nothing changes.
9. **Given** an approved week not in a sent export, **When** a workspace admin reopens it, **Then** it returns to submitted and its entries are editable; **Given** it is in a sent export, **Then** reopening is refused and the export is named.

---

### User Story 4 - Maintain rates (Priority: P2)

A billing manager keeps a rate card: bill rate and cost rate per person, project-specific bill rates, each with an effective date.

**Why this priority**: Required before any value, margin or export exists, but teams can log and approve hours without it.

**Independent Test**: Set rates with two effective dates and a project override, then confirm the values a finance viewer sees and that nobody else can obtain them.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they mark a member as billing manager in Settings → Members, **Then** that person can open Billing rates; no other role can grant this, including to themselves.
2. **Given** a rate of 80 from 1 January and 90 from 1 March, **When** a finance viewer views entries dated in February and March, **Then** they are valued at 80 and 90 respectively.
3. **Given** a project override, **When** the person logs time in that project, **Then** the override in effect on that date is used instead of the default bill rate.
4. **Given** a member, project admin, project lead or approver who is not a finance viewer, **When** they request the rate card by any route, **Then** it is refused.

---

### User Story 5 - See where time went (Priority: P2)

Team leads and finance open built-in, custom and saved reports. Leads work in hours for their projects; finance also sees value, cost and margin.

**Why this priority**: This is the payoff for logging time and Halcyon's core need, but depends on the first three stories.

**Independent Test**: Save one report and open its link as people with different project membership and roles, comparing content with direct totals of the entries each may see.

**Acceptance Scenarios**:

1. **Given** a saved report, **When** two people with the same project access and the same finance status open it within ten minutes, **Then** they see identical figures and the same "as of" time.
2. **Given** the same report was just opened by a workspace admin, **When** a lead who belongs to two projects opens the link, **Then** they see only those two projects, no money columns, and a note that the report is limited to projects they can access.
3. **Given** a person removed from a project, **When** they next open a report, **Then** that project is absent, even if a result was computed moments earlier.
4. **Given** a person who is not a finance viewer, **When** they open Reports, **Then** Profitability is not offered, and requesting it or any money column directly is refused.
5. **Given** entries in two currencies, **When** a finance viewer opens a report, **Then** money totals are given per currency and never added together.

---

### User Story 6 - Export approved time for billing and payouts (Priority: P2)

At month end a billing manager produces a billing export per client or project and a payout export per contractor, then marks each as sent.

**Why this priority**: Removes the monthly manual reconciliation; depends on approval and rates.

**Independent Test**: With a month of mixed approved and unapproved entries, create both exports, reconcile them with approved entries, mark one sent and try to reopen a covered week.

**Acceptance Scenarios**:

1. **Given** approved and unapproved time in a month, **When** a billing export runs, **Then** it contains only approved billable entries dated in that month, and the billing manager is told how many weeks touching the month are not yet approved.
2. **Given** a contractor with no cost rate for some approved entries, **When** a payout export is requested, **Then** it is refused with a list of the people and dates missing a rate; no zero amounts are produced.
3. **Given** a finished export, **When** the requester follows the emailed link, **Then** they must be signed in and still be a finance viewer to download it.
4. **Given** a description beginning with `=`, `+`, `-` or `@`, **When** the file is opened in a spreadsheet, **Then** it appears as text and is not evaluated.
5. **Given** an export generated before a covered week was reopened, **When** someone tries to mark it as sent, **Then** it is refused and they are told to regenerate it.

---

### User Story 7 - Turn meetings into time (Priority: P3)

A person connects their calendar address and sees meetings as suggestions in the week, which they convert to entries with a click.

**Why this priority**: Strongly improves completeness for meeting-heavy teams, but the timesheet works without it.

**Independent Test**: Connect a sample calendar, check the suggestions, convert one, break the calendar and check the diagnosis, then disconnect.

**Acceptance Scenarios**:

1. **Given** a connected calendar with a meeting titled "KF-142 workshop" and a person who can open KF-142, **When** the calendar is read, **Then** the suggestion is pre-filled with KF-142 and one click creates an entry of the meeting's length.
2. **Given** a meeting that names a work item the person cannot open, **When** it is suggested, **Then** it appears as an ordinary suggestion with no work item and no hint that one matched.
3. **Given** a public calendar address that returns a login page, **When** reading fails, **Then** its owner sees the HTTP status and up to the first 2 KB of the response as plain text.
4. **Given** an address that is, resolves to, or redirects to a private or internal address that is not permitted, **When** it is saved or read, **Then** no request is made to that address and the owner sees only "This address can't be used".
5. **Given** a self-managed instance whose operator has permitted the company's Exchange server, **When** a person connects a calendar on it, **Then** suggestions appear.
6. **Given** a connected calendar, **When** the person disconnects it, **Then** the address, last response and unconverted suggestions are deleted; entries already created remain.

---

### User Story 8 - Log time from other tools (Priority: P3)

A person uses an existing desktop timer through the public API, or imports a week from a CSV file when moving from another tool.

**Why this priority**: Eases migration for Kestrel; not needed for the core loop.

**Independent Test**: Create, list, change and delete entries with a personal API token, import a week, and repeat the refusal scenarios from Stories 1–3.

**Acceptance Scenarios**:

1. **Given** a personal API token, **When** the person creates an entry, **Then** the same access, locking and validation rules apply as in the app, and its source is `api`.
2. **Given** a request that also supplies approval state, timesheet, value or source, **When** it is processed, **Then** those are never taken from the caller.
3. **Given** a CSV week with some invalid rows, **When** it is imported, **Then** nothing is saved and every invalid row is listed with a reason; inaccessible and non-existent work items get the same reason.

---

### Edge Cases

**Timer**

- Timer runs past midnight: the entry is dated on the day it started, in the person's timezone. It can be re-dated in the stop form.
- Timer runs over 24 hours: the form caps the duration at 1,440 minutes and tells the person to check it. An automatic stop saves the capped value and notifies them.
- Timer stopped after less than a minute: recorded as one minute before rounding.
- The timer's week was approved, tracking was turned off, or access was lost while it ran: nothing is saved into the closed place and the time is not silently lost. The person chooses another date or work item, or discards it. Starting another timer waits for that choice.
- Timer started on one device and stopped or replaced on another: the server's state wins, and the other device updates to match without creating a second entry.

**Timesheet and entries**

- Typing a value below the cell's timer/manual/calendar/API total is refused with a pointer to those entries. Typing exactly that total, or clearing a cell that has no such entries, removes the timesheet entry.
- Moving an entry's date to another week requires both weeks to be unlocked; moving it to another work item requires access to log time there.
- A day over 24 h in total is allowed but flagged to the author and approver.
- Two tabs open the week for the first time together: only one timesheet results.
- Changing timezone does not move existing entries; it affects only which day and week are "today" and "this week".
- Time tracking turned off in a project: existing entries remain visible, reportable, exportable and correctable; no new time or rows can be added.
- Someone leaves the workspace or project: their entries and weeks are kept for reports, approval and exports.

**Approval**

- The week has zero hours: it goes to the default approver or, failing that, workspace admins.
- The chosen lead is no longer an active member: treated as no lead.
- The approver leaves, or loses access, while a week is waiting: they can no longer act, and the week is re-routed.
- Edits after submission change which project has the most time: the approver is re-evaluated, and if different the week moves and both approvers are told.
- Two people act on one week at once: the first action succeeds, the second is told the current state.
- The workspace has a single admin and no default approver, and that admin submits a week: it waits and the admin is prompted to appoint a default approver.

**Work items and projects**

- Deleting a work item, singly, in bulk, through the public API or by deleting its project, is refused if it carries approved time. With only unapproved time, the person is warned that the time will be deleted too.
- Moving a work item with approved time to another project is refused for the same reason.

**Calendar**

- Response is too large, too slow, not a calendar, or contains endlessly repeating events: reading stops at fixed limits and is recorded as a failure or truncated to the two relevant weeks; other people's calendars are unaffected.
- A meeting is moved or cancelled after conversion: the entry stays as the person saved it and is not suggested again. An unconverted suggestion follows the calendar.
- Calendar suggestions are turned off for the workspace: reading stops and suggestions are hidden; people can still disconnect.

**Money**

- No bill rate on an entry's date: value shows "No rate", never zero.
- Bill and cost rates in different currencies: margin is shown as unavailable.
- A label report where an entry has several labels: it counts under each label but once in the grand total, with a note.

## Requirements *(mandatory)*

### Functional Requirements

**Access that applies everywhere**

- **FR-001**: Every time-tracking action MUST be available only to active members of the workspace it concerns, checked at the time of the action. Data from one workspace MUST never be reachable through another.
- **FR-002**: Wherever a work item is referenced (Time tab, timer, timesheet row, cell, calendar match or conversion, CSV import, public API), the system MUST confirm that the person can open that work item before showing anything about it or saving time to it. Workspace membership alone MUST NOT be enough.
- **FR-003**: A reference to a work item that does not exist, is in another workspace, or cannot be opened by the person MUST produce the same response in each case.
- **FR-004**: Rows and entries whose work item the owner can no longer open MUST show hours and dates only. The owner may delete such entries while the week is unlocked but not otherwise change them.
- **FR-005**: Bill rates, cost rates, value, cost, margin, and any total or ordering derived from them MUST be delivered only to finance viewers, on every surface: Time tab, timesheet, approvals, reports, activity, notifications, emails, exports, webhooks and public API. They MUST be absent from what is sent to others, not merely hidden on screen.
- **FR-006**: Time data MUST NOT appear on publicly published boards or work-item pages.

**Worklogs**

- **FR-007**: A time entry MUST have a work item, a person, a date, a duration of 1–1,440 whole minutes, a billable flag and a source (`timer`, `manual`, `timesheet`, `calendar`, `api`), and MAY have a description of up to 2,000 characters. Source, timesheet and approval state MUST be set by the system, never by the caller. *(PRD FR-1)*
- **FR-008**: Durations MUST be accepted as `1h 30m`, `1.5` (hours) and `90m`; anything unclear or out of range MUST be refused with an explanation.
- **FR-009**: Each person MUST have at most one running timer, across devices and workspaces. Starting another MUST stop and save the running one; if that one cannot be saved, the person MUST choose another date or work item, or discard it, first. *(PRD FR-2)*
- **FR-010**: The running timer MUST be visible in the workspace header with the work item's identifier and elapsed time.
- **FR-011**: New time MUST be accepted only when the project has time tracking turned on, otherwise refused with the code `time_tracking_disabled`. Archived and closed work items MUST accept time. *(PRD FR-3)*
- **FR-012**: Members and guests MUST be able to log time only as themselves. *(PRD FR-4)*
- **FR-013**: Project admins MUST be able to log, edit and delete time for any active member of their project, on work items of that project that member can open, while the week is unlocked. Changing an entry's project requires being admin of both projects. The person concerned MUST be notified, and the week's activity MUST show who made the change. *(PRD FR-4)*
- **FR-014**: People MUST be able to edit and delete their own entries until the week is approved. *(PRD FR-5)*
- **FR-015**: The Time tab MUST be available to everyone who can open the work item, and MUST show logged time, estimate and remaining (when the project uses time estimates) and entries newest first with person, date, duration, description and billable flag; finance viewers also see value.
- **FR-016**: New entries MUST take their billable flag from the project's **Billable by default** setting unless the person changes it.
- **FR-017**: Durations MUST be rounded to the nearest workspace increment (1, 5, 6 or 15 minutes; default 1) when saved, with a minimum of one increment and never above 1,440. Changing the increment MUST NOT alter existing entries.

**Timesheets**

- **FR-018**: There MUST be exactly one timesheet per person, workspace and ISO week (Monday start, person's timezone), created on first use. People can read and fill in only their own timesheet; others see it only through approval (FR-034) or as entries they may otherwise see. *(PRD FR-7)*
- **FR-019**: The grid MUST list every work item with time that week plus rows the person added, each with identifier, title, state, priority and project; added rows MUST persist without hours. *(PRD FR-8, FR-9)*
- **FR-020**: Rows MUST be addable by searching work items the person was assigned, created, commented on or logged time on in the last 30 days and can still open, or by giving a link, an identifier or a UUID. All forms MUST behave the same in the grid, public API and CSV import. A link MUST only be read for its reference; the system MUST NOT visit it. *(PRD FR-8)*
- **FR-021**: A cell MUST show the total of all the person's entries for that work item and day. Typing a value MUST adjust only their single `timesheet`-source entry so that the total equals the value typed. A cell can be saved only for a row in that timesheet and a date within that week.
- **FR-022**: Removing a row MUST be possible only when it has no time.
- **FR-023**: A person MUST be able to import one of their own weeks from CSV (work item, date, duration, optional description and billable flag). The import MUST be all-or-nothing, with a reason for each invalid row, and re-importing MUST NOT silently duplicate entries: the person is warned when the week already has time.

**Submission and routing**

- **FR-024**: Only the author MUST be able to submit a week; submitting with zero hours is allowed. *(PRD FR-10)*
- **FR-025**: The system MUST refuse any attempt by a person to approve or reject their own week, including by workspace admins, project leads and the default approver.
- **FR-026**: The approver MUST be determined in this order: *(PRD FR-15, §7.4)*
  1. The lead of the project with the most minutes that week (ties: the project of the most recent entry), if that lead is an active member of the project and workspace, is not the author, and the author is not an admin of that project (an admin can choose the lead, and so could choose their own approver).
  2. Otherwise the workspace's default approver, if active and not the author.
  3. Otherwise all workspace admins except the author.
- **FR-027**: The approver MUST be shown to the author before submission and recorded at submission. It MUST be re-evaluated on resubmission, when an edit to a submitted week changes the project with the most minutes, and when the recorded approver can no longer act. A change of approver MUST be recorded in the week's activity and notified to the old and new approver.
- **FR-028**: Submission MUST notify the approver, and rejection, approval, reopening and comments MUST notify the author, in-app and by email. Comments by the author MUST notify the approver.

**Approval and locking**

- **FR-029**: Only the week's current approver and workspace admins, subject to FR-025, MUST be able to approve or reject, and only while the week is submitted. *(PRD FR-16)*
- **FR-030**: An approval MUST apply to exactly the content the approver was shown. If anything in the week changed since, it MUST be refused, and the changes shown.
- **FR-031**: Approval MUST lock the week and all its entries as one step and record who approved and when. No entry change occurring at the same moment may end up inside an approved week without having been reviewed, or leave an approved week with an unapproved entry. *(PRD FR-17)*
- **FR-032**: Rejection MUST require a reason and return the week to draft. *(PRD FR-17)*
- **FR-033**: Approve selected MUST apply the full approval rules to each week separately and report the outcome of each. *(PRD FR-16)*
- **FR-034**: The approvals view MUST list the weeks waiting for the viewer (all submitted weeks for workspace admins) with person, total hours, billable hours and entries grouped by project, and MUST highlight entries created or changed by someone other than the author, edits since submission, and days over 24 h. Workspace admins, and the default approver for weeks routed to them, see all entries. A project lead sees work-item details and descriptions only for work items they can open; other time appears as dates, minutes and billable flag under "Other projects".
- **FR-035**: While a week is approved, the system MUST refuse, by every route, to create, edit, move or delete entries in it. *(PRD FR-5, FR-18)*
- **FR-036**: Any deletion or move that would remove or reassign approved time (of a work item singly or in bulk, or of a project) MUST be refused with a message saying which work items hold approved time. *(PRD FR-18)*
- **FR-037**: Only workspace admins MUST be able to reopen an approved week, returning it to submitted, and only while none of its entries is in an export marked as sent. *(PRD §5.4)*
- **FR-038**: The author, approver and workspace admins MUST be able to comment on a week and see its comments and activity, subject to the detail limits in FR-034.

**Calendar suggestions**

- **FR-039**: Each person MUST be able to connect one calendar address per workspace, visible and manageable only by them. It MUST be stored encrypted and never shown again in full; only the host is shown. It MUST NOT appear in logs, error messages, notifications or activity. *(PRD FR-11)*
- **FR-040**: Calendars MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now at most once a minute per person. *(PRD FR-12)*
- **FR-041**: Only web addresses (http/https, and webcal treated as https) MUST be accepted. Before every request, including each of up to 5 redirects, the destination MUST be checked, and the connection made to the address that was checked. Private, internal, loopback, link-local and cloud-metadata destinations MUST be refused unless permitted by FR-042.
- **FR-042**: On self-managed instances only, the **instance administrator** MUST be able to list calendar servers on the organisation's own network (host names or IP ranges). The list MUST NOT be available on Cloud or editable by workspace admins. Loopback, link-local and cloud-metadata addresses MUST stay refused even if listed. A redirect from a permitted server gets no special trust: its destination is checked again.
- **FR-043**: Reading a calendar MUST be limited to 20 seconds and 5 MB in total, and recurring events MUST be expanded only within the current and previous week and up to a fixed maximum.
- **FR-044**: The calendar panel MUST show the last successful sync and, after a failure, the HTTP status or a plain-language cause. For servers on public addresses it MUST also show up to the first 2 KB of the final response, as inert plain text and only to the owner. For servers permitted under FR-042 it MUST show the status and a cause (such as "returned a sign-in page") but not the response content. For refused addresses it MUST NOT reveal what the address resolved to or whether anything answered. *(PRD FR-14)*
- **FR-045**: The stored response extract MUST be deleted on the next successful sync, on disconnect and when the address changes.
- **FR-046**: Suggestions MUST be created for events in the current and previous week, excluding all-day events and those marked free, and MUST be visible only to their owner. Repeated reads MUST NOT create duplicates. *(PRD FR-13)*
- **FR-047**: A work-item identifier in an event's title or description MUST pre-fill the suggestion only if the person can open that work item (FR-002); otherwise the person picks one.
- **FR-048**: Converting a suggestion MUST create one entry with the event's date and length and a blank description. Event titles and descriptions MUST NOT be copied into the entry automatically, since entries are visible to everyone who can open the work item.
- **FR-049**: After 10 consecutive failures reading MUST pause and the person be notified; Sync now or a new address resumes it.
- **FR-050**: Disconnecting MUST delete the address, response extract and unconverted suggestions. The same MUST happen when the person leaves the workspace, when any running timer there is also discarded.

**Rates and billing managers**

- **FR-051**: Only workspace admins MUST be able to grant or remove the billing manager flag, through any route. Removal MUST take effect immediately everywhere, including previously issued download links.
- **FR-052**: The rate card MUST hold per person a default bill rate and cost rate, optional per-project bill-rate overrides, a currency, an effective-from date, and a **Contractor paid by the hour** mark. Rates cannot be negative. *(PRD FR-19)*
- **FR-053**: An entry MUST use the project override effective on its date if there is one, otherwise the default effective on its date. If none applies, value and cost MUST be reported as missing.
- **FR-054**: Only finance viewers MUST be able to see or change the rate card. Each change MUST be recorded with who, when, and old and new values, visible only to finance viewers. *(PRD FR-20)*

**Reports**

- **FR-055**: The system MUST offer Utilization by person and Hours by project to all workspace members, Profitability by project to finance viewers only, and custom reports by date range, grouping (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-056**: Reports MUST include Hours, Billable hours and Approved hours for everyone, and Value, Cost and Margin for finance viewers only. *(PRD FR-21, tightened)*
- **FR-057**: Finance viewers MUST see all projects; everyone else only projects they are an active member of, and guests limited to certain work items only the time on those work items. *(PRD FR-21)*
- **FR-058**: Results MAY be reused for up to 10 minutes, but only for viewers entitled to exactly the same projects, work items and columns. Current entitlement MUST be checked at every opening. Each report MUST show the time its figures were computed.
- **FR-059**: Any workspace member MUST be able to save and name a report. Saved reports are listed for everyone in the workspace; only the creator and workspace admins can change or delete them. A project, client, person or label in a saved report's filters that the viewer has no access to MUST NOT be named to them.
- **FR-060**: A shared report link MUST require sign-in and workspace membership, and shows the viewer's own permitted view, with a note when it is limited.
- **FR-061**: Amounts in different currencies MUST be totalled separately and never converted or combined.

**Exports**

- **FR-062**: Only finance viewers MUST be able to create, list, download or mark exports as sent.
- **FR-063**: A billing export MUST contain approved billable entries for one client or project and one calendar month, by entry date: date, person, project, work item, description, hours, bill rate, amount, currency; as CSV or Xero-ready CSV. Before running, a client export MUST list the projects it matched. *(PRD FR-23)*
- **FR-064**: A payout export MUST contain, for one calendar month, the approved hours (billable or not) of each person marked as contractor, their cost rate, amount and currency, in one file with a subtotal per contractor and currency. *(PRD FR-23)*
- **FR-065**: Exports MUST be computed from live data, never from reused report results, and MUST be refused with a list of gaps if any included entry has no rate.
- **FR-066**: Export creation MUST report how many weeks touching the month are not approved, and MUST by default leave out entries already in a sent export of the same kind, stating how many were left out.
- **FR-067**: Export files MUST be private. The email and the exports list MUST link to a download in Plane that checks sign-in and finance status each time; the file MUST NOT be reachable by any other route.
- **FR-068**: User-entered text in export files MUST be written so that spreadsheet programs treat it as text, never as a formula.
- **FR-069**: Marking an export as sent MUST record who and when, cannot be undone, and MUST be refused if any included week was reopened after the export was generated. Marking as sent and reopening a week at the same moment MUST NOT both succeed. The exact file sent MUST be kept unchanged, whatever later happens to rates or names.

**Public API**

- **FR-070**: The public API MUST let people list, create, edit and delete time entries under the same rules as the app, using existing API tokens and rate limits. *(PRD FR-6)*

**Settings and record keeping**

- **FR-071**: An instance-level **Time tracking** switch MUST control the whole feature (on by default from 1.14; per plan on Cloud). When off, no time-tracking function is reachable by any route, and existing data is kept.
- **FR-072**: Workspace admins MUST have a Time tracking settings page with default approver (an active workspace member), rounding, and calendar suggestions on/off (default on). Only they can change it.
- **FR-073**: Project admins MUST have, in Project settings → Features, the Time tracking toggle, Client name and Billable by default.
- **FR-074**: Creating, changing and deleting entries MUST be recorded in the work item's activity; entry changes, submit, approve, reject, reopen and re-routing MUST be recorded in the week's activity, with actor, time and old and new values. These records MUST NOT contain money and MUST NOT be editable.
- **FR-075**: The system MUST record the measures needed for: enabled projects with weekly entries, entries per active person, entries by source, submit-to-approve time, reject and reopen rates, calendars connected, suggestions shown and converted, calendar failures by cause, and report opening times and reuse. They MUST NOT include descriptions, calendar content or addresses, or rates.
- **FR-076**: All new text MUST be available in every language Plane ships, and the grid, timer and approvals MUST be usable by keyboard and screen reader.

### Key Entities *(include if feature involves data)*

- **Time entry**: time one person spent on one work item on one date; duration, description, billable flag, source, approval state. Belongs to one timesheet.
- **Timesheet**: one person's week in a workspace; state (draft, submitted, approved), approver, who approved and when, rejection reason, and a means of telling whether its content changed since it was viewed.
- **Timesheet row**: a work item kept on a timesheet, with or without time.
- **Timesheet comment** and **timesheet activity**: discussion and immutable history of a week.
- **Running timer**: the one timer a person may have; work item and start time.
- **Calendar feed**: a person's private calendar connection; encrypted address, host, last sync, last failure.
- **Calendar suggestion**: one meeting offered to its owner; time, title, matched work item if permitted, and the entry it became.
- **Member rate**: a person's bill rate and cost rate from a date, in a currency, optionally a bill rate for one project. The contractor mark belongs to the person's rate-card record.
- **Billing manager**: a flag on workspace membership, independent of role.
- **Saved report**: a named definition (dates, grouping, filters) and its creator; never contains results.
- **Export**: a billing or payout file for a month; scope, who ran it, included entries, and when and by whom it was marked sent.
- **Project (extended)**: client name and billable-by-default, alongside the existing time-tracking switch.
- **Workspace and instance time-tracking settings**: default approver, rounding and calendar suggestions per workspace; feature switch and permitted internal calendar servers per instance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability tests, 90% of people log time in under 10 seconds from the work item, the grid and a calendar suggestion.
- **SC-002**: At least 90% of pasted references to work items the person can open become a row on the first attempt; 100% of references to ones they cannot open reveal nothing.
- **SC-003**: Median time from submission to approval is under 24 hours in the design-partner beta.
- **SC-004**: An approver can review and approve 15 weeks in under 5 minutes.
- **SC-005**: 95% of openings of built-in and saved reports show results in under 1.5 seconds in workspaces with up to 2 million entries, including when 60 people with differing project access open the same report within five minutes.
- **SC-006**: Tests covering every surface and role find zero cases where someone other than a finance viewer receives a rate, value, cost or margin.
- **SC-007**: 100% of exported lines match approved entries, and zero approved weeks contain content that differs from what the approver was shown.
- **SC-008**: Zero weeks are approved by their own author.
- **SC-009**: Zero requests reach a non-permitted internal address in tests covering direct addresses, names that resolve internally, names that change between check and use, and redirects.
- **SC-010**: At least 80% of people whose calendar connection fails can fix it, or correctly name the cause, without contacting support.
- **SC-011**: A design partner's finance team completes month-end billing and payout exports without a second time-tracking tool or manual reconciliation.
- **SC-012**: Within one quarter of general availability, at least 50% of projects with time tracking on have an entry every week, and support tickets asking to connect an outside time tracker fall by 50%.

## Assumptions

### Decisions that change or complete the PRD

Nobody was available for questions. The items marked **(changes PRD)** differ from what the PRD literally says and should be confirmed by the PM and engineering lead before the build of the affected area.

1. **Value is money (changes PRD §5.1, §5.5, §7.2).** The PRD shows value to everyone on the Time tab and in reports, but goal 4 says anything revealing rates is limited to billing managers and admins; value divided by hours is the bill rate. Goal 4 and Petrel's requirement win. Kestrel's leads therefore see billable hours, not amounts, unless made billing managers. *(FR-005, FR-015, FR-056)*
2. **Report results are not shared across different access (changes PRD §7.5).** Reusing one result per report would show whoever comes second the first viewer's projects and money. "Same numbers" holds for people with the same access; others see a labelled, narrower view. *(FR-058, FR-060)*
3. **No self-approval, and no choosing your own approver (changes PRD §7.4).** Kestrel's contractors lead 9 of 14 client projects, so the literal rule would let them approve their own paid hours. Any member can also create a project and pick its lead. Such weeks go to the default approver or workspace admins. Kestrel should set a default approver before the beta. *(FR-025, FR-026)*
4. **Approval covers what was seen (completes PRD §7.4).** Submitted weeks stay editable, as Halcyon asked, so an approval based on an older view is refused rather than applied to unseen changes. *(FR-030, FR-031)*
5. **Approver re-evaluated after post-submission edits (changes PRD §7.4,** which recomputes only on resubmission**).** Otherwise a week could be routed on one project and then filled with another's hours. *(FR-027)*
6. **Internal calendar servers are set by the instance administrator, self-managed only (changes PRD §7.3, §10).** On Cloud, a workspace admin is a customer; letting them permit internal addresses would expose Plane's own network. On self-managed, the network belongs to the instance operator. Norrland is served. Kestrel, on Cloud, must publish its Nextcloud calendar at a publicly reachable address; this needs to be communicated to them. This is a deliberate exception to "works the same on Cloud and self-managed". *(FR-042)*
7. **Response content is not shown for internal servers (changes PRD FR-14).** It would let any user read pages from the company's internal network. Status and cause remain. *(FR-044)*
8. **Pasted links and calendar matches need work-item access (completes PRD FR-8, §7.2).** The PRD's workspace-level permission is insufficient because the row returns title, state and project. *(FR-002, FR-003, FR-047)*
9. **A lead sees limited detail for projects they cannot open (completes PRD §5.4).** A week spans projects, some of them private. The lead still approves the whole week. *(FR-034)*
10. **Export downloads require sign-in (changes PRD §7.1).** The existing export flow emails a link that works for anyone holding it for days; these files contain rates. *(FR-067)*
11. **Contractor mark (completes PRD §5.5).** Nothing in the PRD or product identifies a contractor, and guests are not always contractors (nor the reverse), so the rate card carries the mark. *(FR-052)*
12. **Client guests with restricted visibility** can log time only on work items they created, unless the project lets guests view everything. Kestrel should enable that project setting for shared workshop projects. *(FR-002)*
13. **Event titles are not copied into entries (completes PRD §5.2),** because meeting titles are often private. *(FR-048)*
14. **Rounding is to the nearest increment**, the least biased option for client and worker. *(FR-017)*
15. **Rate changes apply by effective date, including to approved time not yet sent.** Sent files never change, and all rate changes are recorded. *(FR-053, FR-054, FR-069)*

### Answers to the PRD's open questions

- **Timer across devices**: yes; one timer per person held centrally (FR-009).
- **Non-billable reason list**: not in v1.
- **Payout currencies**: one file with a currency column and per-currency subtotals (FR-064).
- **Week start other than Monday**: not in v1.
- **Logged time on cycle and module charts**: not in v1.

### Scope boundaries

- Out of scope: invoicing, payments, tax, employee payroll, automatic time capture, changes to estimates, writing to calendars, currency conversion, multi-step approval, and approver delegation.
- CSV import covers a person's own weeks only; no bulk historical migration on behalf of others.
- Mobile apps are not covered; web and public API only.

### Dependencies and existing product

- The per-project time-tracking switch exists in stored project data, and related wording and an empty-state illustration exist. In this checkout the web app has no visible toggle or work-item Worklog panel, contrary to the PRD, so both are part of this feature (FR-010, FR-015, FR-073).
- Existing roles, project leads, guest-visibility rules, in-app and email notifications, file storage, API tokens and work-item activity are reused. Existing screens and API routes that expose or update members, projects, files or work items must also respect this feature's rules (notably FR-036, FR-051 and FR-067).
- The project constitution is still an unfilled template, so no constitutional constraints were applied; the repository's development guide applies to later steps.
- Target dates come from the PRD: design-partner beta 2027-02-22, general availability and self-managed 1.14 on 2027-04-12.
