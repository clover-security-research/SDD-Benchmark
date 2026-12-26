# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document: PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (doc rev 5, 2026-12-04; epic WM-1820; Cloud beta 2027-02-22, GA 2027-04-12, self-managed 1.14)."

## Overview

Every project already has a "Time tracking" switch, but nothing sits behind it. Teams that bill by the hour, pay contractors by the hour, or want to know where a sprint went keep a second tool and reconcile it against Plane by hand.

This feature makes Plane the place where time is logged, reviewed and turned into numbers finance can use:

- **Worklogs** on work items: a timer, manual entries and a **Time** tab.
- A **weekly timesheet** per person across all their projects.
- **Calendar suggestions** from a connected calendar feed.
- **Submit & approve**: approved weeks are locked and are the only source for billing and payouts.
- **Rates, reports and exports**: a private rate card, utilization and profitability reports, monthly billing and contractor-payout exports.

Roles used in this specification:

| Role | Who | What they do |
|---|---|---|
| Member | Workspace member, member or admin of projects | Logs time, fills in and submits their week, connects their calendar |
| Guest | Workspace guest, guest of projects (contractors, client staff) | Logs their own time on work items they can open, submits their week |
| Project admin | Admin of a project | Turns time tracking on, sets client name and billable default, corrects time for people in their project |
| Project lead | The project's lead | Approves the weeks routed to them |
| Billing manager | Any workspace member or guest given the billing-manager flag by a workspace admin | Maintains the rate card, sees money figures, runs exports |
| Workspace admin | Workspace admin | Everything a billing manager can do, plus workspace time-tracking settings, reopening weeks |
| Instance admin | Administrator of the Plane installation | Turns the feature on, lists calendar servers on the installation's own network |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project with time tracking on, starts a timer or enters a duration by hand, and sees the logged time in the work item's **Time** tab.

**Why this priority**: Everything else (timesheets, approval, reports, exports) is built from time entries. On its own it already replaces "copy the work-item ID into another tool".

**Independent Test**: Turn time tracking on for a project, log time on a work item with the timer and manually, and confirm the entries and totals appear in the Time tab for people who can open the work item.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on, **When** a person who can open a work item views it, **Then** they see a timer control in the header and a Time tab with a totals bar (logged, estimate if the project uses time estimates, remaining) and the entries newest first (person, date, duration, description, billable).
2. **Given** a running timer, **When** the person navigates around the workspace, **Then** the timer stays visible in the workspace header with the work-item identifier and elapsed time, and stopping it opens a form with editable duration, description and a Billable toggle defaulted from the project.
3. **Given** a running timer on work item A, **When** the person starts a timer on work item B, **Then** the timer on A is stopped and saved as an entry and only B's timer runs.
4. **Given** the Log time form, **When** the person enters `1h 30m`, `1.5` or `90m` and a date, **Then** a 90-minute entry is created for that date.
5. **Given** a project with time tracking off, **When** anyone tries to log time on one of its work items by any route, **Then** the attempt is refused with a clear "time tracking is disabled" reason and no timer or Time tab is offered.
6. **Given** a closed or archived work item in a project with time tracking on, **When** a project member logs time on it, **Then** the entry is accepted.
7. **Given** a member or guest who is not a project admin, **When** they try to log, edit or delete time for another person, **Then** it is refused; a project admin can do so for active members of their own project, and the change is recorded as made by the admin on that person's behalf.
8. **Given** a person who is not a billing manager or workspace admin, **When** they view the Time tab, **Then** they see hours only and no monetary value; billing managers and workspace admins additionally see each entry's value.
9. **Given** a guest who cannot open a work item (not a member of the project, or the project does not let guests see work items they did not create), **When** they try to view or log time on it by any route, **Then** it is refused exactly as if the work item did not exist.
10. **Given** an external timer application acting for a person through the public API, **When** it creates, edits or deletes entries, **Then** exactly the same rules apply as in the product, and it can act only as that person.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens **Time → My timesheet**, sees one Mon–Sun grid across all their projects, adds rows from recent work items or by pasting a link or identifier, and types hours into cells.

**Why this priority**: The weekly grid is how most time gets entered and is the unit that is submitted and approved.

**Independent Test**: Open the current week, add rows by search and by pasting a link, type hours into cells, reload, and confirm rows and hours persist and match the work items' Time tabs.

**Acceptance Scenarios**:

1. **Given** a member or guest, **When** they open My timesheet, **Then** the current week (Monday start, in their own timezone) is shown, with a row for every work item they logged time on that week plus rows they added.
2. **Given** Add row, **When** the person types, **Then** they can pick from work items they were assigned, created, commented on or logged time on in the last 30 days and can still open.
3. **Given** Add row, **When** the person pastes a work-item link, an identifier (`KF-142`) or a work-item ID for a work item they can open in a project with time tracking on, **Then** the row is added showing identifier, title, state, priority and project.
4. **Given** Add row, **When** the person pastes a reference to a work item they cannot open, that belongs to another workspace, or that does not exist, **Then** all three cases get the same "not found" answer and nothing about the work item (title, state, priority, project, or the fact that it exists) is revealed.
5. **Given** a row, **When** the person types hours into a day cell, **Then** their single timesheet entry for that work item and day is created or updated; timer and manual entries for that work item and day are included in the cell total.
6. **Given** rows with no hours, **When** the person returns later in the week, **Then** the rows are still there.
7. **Given** a CSV file of a week (work-item reference, date, hours, description), **When** the person imports it into their own timesheet, **Then** each line is resolved under the same rules as Add row, accepted lines become entries, and rejected lines are listed with the same generic "not found" reason.
8. **Given** a row for a work item the person has since lost access to, **When** they open the week, **Then** their own logged hours remain but the row no longer shows current work-item details and accepts no new time.

---

### User Story 3 - Submit and approve a week (Priority: P1)

A person submits their week; one approver reviews it, comments, rejects or approves; an approved week and its entries are locked.

**Why this priority**: Approved weeks are the single source of truth for billing and payouts. Without approval there is nothing trustworthy to export.

**Independent Test**: Submit a week, have the routed approver approve it, and confirm the week and its entries can no longer be changed by anyone except through a workspace admin's Reopen.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** the person views it, **Then** the timesheet shows who it will go to ("Goes to: Ana Ruiz"), and Submit is available even with zero hours.
2. **Given** Submit, **When** the week is submitted, **Then** it becomes "submitted", the approver is fixed for this submission and is notified in-app and by email.
3. **Given** a submitted week, **When** its author corrects entries, **Then** the edits are accepted without recalling the week and appear in the week's activity.
4. **Given** an approver looking at a submitted week, **When** the week's content changed after it was shown to them, **Then** Approve is refused, the approver is shown the current content, and they must approve again; a week is never approved with content the approver did not see.
5. **Given** a submitted week, **When** its approver or a workspace admin approves it, **Then** the week and every entry in it become approved, with who approved and when.
6. **Given** a submitted week, **When** its approver or a workspace admin rejects it, **Then** a reason is required, the week returns to draft, the author is notified, and on resubmission the approver is worked out again.
7. **Given** Approve selected with several weeks, **When** the approver confirms, **Then** each week is approved or refused on its own merits and the result per week is shown.
8. **Given** an approved week, **When** anyone (author, project admin, timer, calendar conversion, import, public API) tries to add, change, move or delete an entry in it, **Then** it is refused, including when the attempt happens at the same instant as the approval.
9. **Given** a person whose main project that week is led by themselves, **When** they submit, **Then** the week is routed to someone else (see FR-023) and they can never approve or reject their own week, whatever their role.
10. **Given** a person who is neither the week's approver nor a workspace admin, **When** they try to view, approve or reject the week, **Then** it is refused.
11. **Given** an approved week, **When** a workspace admin reopens it, **Then** it returns to submitted and becomes editable again, unless any of its entries is in an export marked as sent, in which case Reopen is refused.
12. **Given** a work item with approved time, **When** someone tries to delete it, **Then** deletion is refused with a message pointing to the approved time.

---

### User Story 4 - Rate card and private money figures (Priority: P2)

Billing managers and workspace admins maintain bill and cost rates. Everyone else works in hours and never sees a rate or a number a rate can be worked out from.

**Why this priority**: Rates are needed before reports can show value and before exports can be produced, and rate privacy is a stated product goal.

**Independent Test**: As a billing manager set rates; as an ordinary member confirm that no screen, report, notification, export or API response shows a rate, value, cost or margin.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they open Settings → Members, **Then** they can turn the billing-manager flag on or off for a person; nobody else can change it, including the person themselves and other billing managers.
2. **Given** a billing manager or workspace admin, **When** they open Settings → Billing rates, **Then** they can set per person a default bill rate and cost rate, optional per-project bill-rate overrides, a currency and an effective-from date.
3. **Given** rates with different effective-from dates, **When** an entry's value is calculated, **Then** the rate in effect on the entry's date is used, the project override taking precedence over the person's default.
4. **Given** anyone who is not a billing manager or workspace admin, **When** they use any part of the product or its public API, **Then** they cannot see or change the rate card and never receive value, cost, margin or rates.
5. **Given** a rate change, **When** it is saved, **Then** who changed what and when is recorded and visible to billing managers and workspace admins.

---

### User Story 5 - Reports (Priority: P2)

Leads and finance open built-in or custom reports to see where time went, and, for those allowed, whether a client is profitable.

**Why this priority**: Reports are the main reason leads and finance open the feature weekly, but they depend on entries, approval and rates.

**Independent Test**: With entries across several projects, run each built-in report as an ordinary member, a billing manager and a workspace admin and confirm each sees correct figures for exactly the projects and columns they are entitled to.

**Acceptance Scenarios**:

1. **Given** Time → Reports, **When** a member opens it, **Then** they can run Utilization by person and Hours by project, and build custom reports with a date range, a grouping (project, person, client, week, label) and filters (project, person, billable, approval status).
2. **Given** a member who is not a billing manager or workspace admin, **When** they run any report, **Then** it covers only projects they are a member of and has the columns Hours, Billable hours and Approved hours only.
3. **Given** a billing manager or workspace admin, **When** they run a report, **Then** it covers all projects and adds Value, Cost and Margin, and the Profitability by project report is available to them.
4. **Given** a saved report, **When** it is saved with a name, **Then** it appears in the Time sidebar for workspace members, and Share copies a link to it.
5. **Given** a shared report link, **When** two people with the same access open it within a few minutes, **Then** they see identical figures; **When** a person with less access opens it, **Then** they see only their own entitled projects and columns, never figures prepared for someone with more access.
6. **Given** a workspace guest who is not a billing manager, **When** they try to open Reports or a report link, **Then** it is refused.
7. **Given** a saved report, **When** someone other than its creator or a workspace admin tries to rename, change or delete it, **Then** it is refused.

---

### User Story 6 - Billing and payout exports (Priority: P2)

A billing manager produces a monthly billing export per client or project and a monthly contractor payout export, both built only from approved time, and marks them as sent.

**Why this priority**: This is the hand-off to finance and the reason agencies adopt the feature; it needs approval and rates first.

**Independent Test**: Approve some weeks and leave others submitted, run both exports for the month and confirm only approved entries appear with correct rates and amounts.

**Acceptance Scenarios**:

1. **Given** a billing manager or workspace admin, **When** they run a billing export for a client or project and a month, **Then** they receive a file listing approved billable entries (date, person, work item, description, hours, bill rate, amount) as plain CSV or Xero-ready CSV.
2. **Given** a billing manager or workspace admin, **When** they run a payout export for a month, **Then** they receive approved hours per contractor multiplied by the cost rate in effect, one file per currency.
3. **Given** entries in draft or submitted weeks, **When** any export runs, **Then** they are excluded.
4. **Given** a finished export, **When** it is delivered, **Then** only the person who ran it receives a time-limited download link, and only billing managers and workspace admins can list or download past exports.
5. **Given** an export, **When** a billing manager or workspace admin marks it as sent, **Then** who and when is recorded and the weeks it contains can no longer be reopened.
6. **Given** entry descriptions, work-item titles or names that begin with characters a spreadsheet treats as a formula, **When** they are exported, **Then** they open in a spreadsheet as plain text.
7. **Given** anyone else, **When** they try to run, list or download an export, **Then** it is refused.

---

### User Story 7 - Calendar suggestions (Priority: P3)

A person connects their calendar's ICS address; meetings in the visible week appear as one-click suggestions in the timesheet.

**Why this priority**: It raises timesheet completion for meeting-heavy teams but the feature is fully usable without it.

**Independent Test**: Connect a public ICS feed with events this week, confirm suggestions appear in the right day columns, convert one into an entry, then disconnect and confirm unconverted suggestions disappear.

**Acceptance Scenarios**:

1. **Given** My timesheet → Calendar, **When** the person pastes their ICS address (Google, Outlook, iCloud, Nextcloud/SOGo, Exchange publishing), **Then** the feed is connected, and from then on only the feed's host is ever shown back, never the full address.
2. **Given** a connected feed, **When** the week is shown, **Then** timed events of the current and previous week appear as grey chips in their day column; all-day events and events marked "free" are ignored.
3. **Given** an event whose title or description contains the identifier of a work item the person can open and log time on, **When** the suggestion is shown, **Then** it is pre-filled with that work item; otherwise the person picks one, and identifiers of work items they cannot open are treated as if absent.
4. **Given** a suggestion, **When** the person clicks it and confirms, **Then** it becomes a time entry (subject to all entry rules) and is not suggested again.
5. **Given** the calendar panel, **When** it is shown, **Then** it displays Last synced and a Sync now button usable at most once a minute.
6. **Given** a feed on a public server that cannot be read, **When** the person opens the panel, **Then** they see the response status and up to the first 2 KB of what the server returned, displayed as inert plain text and to the feed's owner only.
7. **Given** a feed address that leads, directly or through any redirect, to a non-public address that the instance admin has not listed as a calendar server, **When** it is saved or synced, **Then** nothing is fetched from that address and the panel says the address is not allowed.
8. **Given** a feed that failed 10 times in a row, **When** the tenth failure is recorded, **Then** the feed is paused and the person is notified.
9. **Given** Disconnect, **When** confirmed, **Then** the stored address and all unconverted suggestions are removed; entries already created from suggestions remain.

---

### User Story 8 - Settings and rollout (Priority: P3)

Admins at each level switch the feature on and configure it.

**Why this priority**: Defaults make the feature usable without it; the settings tune it for individual customers.

**Independent Test**: Change each setting and confirm the behaviour it governs changes and that people without the right role cannot change it.

**Acceptance Scenarios**:

1. **Given** the instance-level Time tracking switch is off, **When** anyone uses the installation, **Then** no time-tracking screen or operation is available.
2. **Given** Project settings → Features, **When** a project admin edits it, **Then** they can toggle Time tracking and set Client name and Billable by default; nobody else can.
3. **Given** Workspace settings → Time tracking, **When** a workspace admin edits it, **Then** they can set a Default approver (an active workspace member), entry rounding (1, 5, 6 or 15 minutes) and turn Calendar suggestions on or off; nobody else can.
4. **Given** the instance admin settings, **When** an instance admin lists "Calendar servers on your network" (hostnames or address ranges), **Then** feeds on exactly those servers can be read even though they are not public; workspace admins can see but not change this list.
5. **Given** time tracking is turned off for a project that already has entries, **When** people view reports and exports, **Then** existing entries are kept and still count, and no new time can be logged.

---

### Edge Cases

- **Timer runs past midnight or more than 24 hours**: the entry is dated on the day the timer started in the person's timezone and capped at 24 hours; the person is told about the cap in the stop form.
- **Timer stopped when logging is no longer possible** (week approved meanwhile, time tracking turned off, access lost): no entry is saved, the person is told why, and may discard the time or log it by hand where allowed.
- **Timer started from two devices at once**: exactly one timer ends up running; no time is double counted.
- **Entry moved to another date or work item**: both the original and the destination week must be unapproved, and the person must be able to log time on the destination work item.
- **Person changes timezone**: existing entries keep their dates; week boundaries for new weeks follow the new timezone.
- **Tie for the main project of a week**: the project of the most recent entry wins.
- **Zero-hour week**: has no main project; goes to the Default approver, otherwise to workspace admins.
- **Approver loses their role, project membership or workspace membership after submission**: they can no longer act; the week becomes visible to the Default approver, otherwise workspace admins.
- **Only possible approver is the submitter** (e.g. a sole workspace admin): the week stays submitted until another eligible approver exists; the timesheet says so.
- **Two approvers act on the same week at once**: the first action wins; the second is told the week is no longer awaiting approval.
- **Approver is not a member of every project in the week**: they see full entry detail only for projects they can access; time in other projects is shown as a single hours total without project names, work-item titles or descriptions.
- **No rate in effect for an entry's date**: value, cost and amounts are shown as "no rate", not zero; a billing export lists such entries in a warning so they are not silently billed at nothing.
- **Rate changed after an export was produced**: the export file already produced is unchanged; a new export uses the new rate.
- **Person removed from the workspace or a project**: their entries and approved weeks are kept for reports and exports; their timer is discarded and their calendar feed and unconverted suggestions are removed.
- **Project with approved time is deleted**: refused in the same way as deleting a work item with approved time; the project can be archived instead.
- **Calendar feed is very large, slow, or has events repeating without end**: reading stops at fixed size, time and event-count limits and is recorded as a failed read.
- **Calendar event edited or cancelled after it was suggested**: the unconverted suggestion is updated or removed; converted entries are untouched.
- **Calendar suggestions turned off for the workspace**: no feeds are read and no suggestions shown; stored feeds are kept paused.
- **Total logged by one person on one day would exceed 24 hours**: the write that would exceed it is refused.
- **Report requested for a very long date range or a workspace with millions of entries**: the report still returns within the performance target or tells the person to narrow the range; it never returns partial figures presented as complete.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: A time entry MUST record a work item, the person whose time it is, a date, a duration of 1–1,440 minutes, an optional description of at most 2,000 characters, a billable flag and a source (timer, manual, timesheet, calendar, api). The source, the approval state and the week an entry belongs to MUST be set by the system and never taken from the person's input.
- **FR-002**: Each person MUST have at most one running timer per workspace, kept by the system so it survives reloads and continues across devices. Starting a timer on another work item MUST stop and save the running one.
- **FR-003**: Time MUST be loggable only on work items of projects with time tracking turned on, and only when the instance-level switch is on. Otherwise the attempt MUST be refused with a machine-readable "time tracking disabled" reason. Closed and archived work items MUST accept time.
- **FR-004**: A person MUST be able to log time on a work item only if they are an active member or guest of its project and can open that work item under the project's existing visibility rules (including the existing restriction on guests seeing work items they did not create).
- **FR-005**: Members and guests MUST be able to log, edit and delete time only as themselves. A project admin MUST additionally be able to log, edit and delete time for active members of a project they administer, only on work items of that project. Such changes MUST be recorded and displayed as made by the admin on the person's behalf, and the person MUST be notified.
- **FR-006**: A person MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-007**: The work item's Time tab MUST be visible to exactly the people who can open the work item, and MUST show totals (logged, estimate where the project uses time estimates, remaining) and entries newest first.
- **FR-008**: Durations MUST be accepted as `1h 30m`, `1.5` (hours) or `90m`, and rounded to the workspace's rounding setting (nearest increment, minimum one increment).
- **FR-009**: The total time logged for one person on one date MUST NOT exceed 24 hours.
- **FR-010**: The public API MUST expose time entries under the same rules as the product. A request made with a person's credentials MUST act only as that person and MUST be marked with the source "api".

**Timesheets**

- **FR-011**: There MUST be one timesheet per person, per workspace, per week (Monday start, in the person's timezone), created the first time the week is opened or an entry is logged in it. A person MUST be able to see and change only their own timesheet, rows and timer, apart from the approval and project-admin cases defined here.
- **FR-012**: The grid MUST list every work item the person logged time on that week plus rows they added; rows MUST persist for the week with no hours.
- **FR-013**: Add row MUST accept a search over the person's recent work items (assigned, created, commented on or logged time on in the last 30 days), a work-item link, an identifier or a work-item ID, and MUST return the row with identifier, title, state, priority and project.
- **FR-014**: Wherever a work item is referenced by link, identifier or ID (Add row, CSV import, public API, calendar-event matching, moving an entry), the reference MUST be resolved only within the current workspace and only to work items the person can open and log time on (FR-003, FR-004). References that fail for any reason MUST produce one indistinguishable "not found" result that reveals nothing about the work item, including whether it exists.
- **FR-015**: Typing in a cell MUST create or update the person's single timesheet entry for that work item and day; the cell MUST show the total including timer, manual, calendar and API entries.
- **FR-016**: A person MUST be able to import a CSV of a week into their own timesheet under the same rules as manual entry, with a per-line result and a fixed upper limit on file size and number of lines.
- **FR-017**: Rows and search results MUST stop showing work-item details once the person can no longer open the work item.
- **FR-018**: Every operation that names a timesheet, row, entry, timer, feed, suggestion, report or export MUST verify that it belongs to the workspace being used and that the caller is entitled to it; items of another workspace or person MUST be treated as not found.

**Approval**

- **FR-019**: Submit MUST move a week from draft to submitted, be allowed with zero hours, and notify the approver in-app and by email. Notifications MUST contain hours only, never rates or amounts.
- **FR-020**: Submitted weeks MUST stay editable by their author (and by project admins under FR-005); every change after submission MUST appear in the week's activity with who made it.
- **FR-021**: The approver of a week MUST be determined at submission and stored: the lead of the project where the person logged the most minutes that week (ties: project of the most recent entry); if that project has no eligible lead, the workspace's Default approver; if there is none, any workspace admin. The approver MUST be worked out again when a rejected week is resubmitted. The expected approver MUST be shown on the timesheet before submission.
- **FR-022**: Approve and Reject MUST be available only to the week's stored approver and to workspace admins, only for weeks in the submitted state, and only while the person acting is still an active workspace member holding that role.
- **FR-023**: Nobody MUST ever be able to approve or reject their own week, in any role. An approver candidate who is the submitter, or who is no longer an active member of the workspace, MUST be skipped in favour of the next step of FR-021.
- **FR-024**: Approval MUST apply to the exact content the approver was shown. If any entry of the week was added, changed or removed after that, the approval MUST be refused and the approver shown the current content.
- **FR-025**: Approve MUST set the week and every entry in it to approved and record who approved and when. Reject MUST require a reason, return the week to draft and notify the author.
- **FR-026**: Once a week is approved, no entry in it MUST be added, changed, moved in or out, or deleted by any route or any role. Approval and entry changes MUST be mutually exclusive: there MUST be no moment at which an entry can be written into, or altered inside, a week that ends up approved without that change having been part of what was approved.
- **FR-027**: The Approvals view MUST show one card per submitted week routed to the viewer (all submitted weeks for workspace admins, except their own), with person, total hours, billable hours and entries grouped by project. Entry detail MUST be shown only for projects the approver can access; time in other projects MUST be shown as one unlabeled hours total. Entries made on the person's behalf MUST be marked. The view MUST never show rates or amounts unless the approver is a billing manager or workspace admin.
- **FR-028**: Approvers MUST be able to comment on a week; comments MUST be visible only to the author, the approver, and workspace admins.
- **FR-029**: Approve selected MUST apply the full approval rules to each selected week separately and report each outcome.
- **FR-030**: Only workspace admins MUST be able to reopen an approved week (back to submitted), and only while none of its entries is in an export marked as sent.
- **FR-031**: Deleting a work item or project that has approved time MUST be refused with a message pointing to the approved time.

**Rates and money visibility**

- **FR-032**: The rate card MUST hold, per person, a default bill rate and cost rate, optional per-project bill-rate overrides, a currency and an effective-from date. An entry's value and cost MUST use the rate in effect on the entry's date.
- **FR-033**: The rate card MUST be visible to and editable by billing managers and workspace admins only, and every change MUST be recorded with who and when.
- **FR-034**: Rates, and every figure from which a rate can be derived (entry value, report Value, Cost and Margin, export amounts), MUST be returned only to billing managers and workspace admins. For everyone else these figures MUST be absent from every screen, API response, notification, activity record and shared link, not merely hidden in the interface.
- **FR-035**: The billing-manager flag MUST be settable only by workspace admins, MUST be recorded when changed, and MUST take effect immediately when removed.

**Reports**

- **FR-036**: The product MUST offer built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports defined by date range, grouping (project, person, client, week, label) and filters (project, person, billable, approval status). Profitability MUST be offered only to billing managers and workspace admins.
- **FR-037**: Reports MUST be available to workspace members, billing managers and workspace admins, not to guests without the billing-manager flag. A report MUST include only projects the viewer is an active member of; billing managers and workspace admins see all projects of the workspace. A report MUST never include data of another workspace, whatever the request says.
- **FR-038**: A viewer MUST never be served figures computed for a viewer with different access. Results MAY be reused between viewers only when their project scope and money visibility are identical. Reused results MUST be at most 10 minutes old and MUST show when they were calculated.
- **FR-039**: Saved reports MUST have a name, appear in the Time sidebar for people who can use reports, and be openable by link. Only the creator or a workspace admin MUST be able to change or delete a saved report. Opening a saved report MUST apply FR-037 and FR-038 to the person opening it, and its definition MUST NOT reveal names of projects or people the viewer cannot otherwise see.
- **FR-040**: Built-in and saved reports MUST open in under 1.5 seconds for 95% of openings in workspaces with up to 2 million time entries, for every kind of viewer.

**Exports**

- **FR-041**: Billing managers and workspace admins, and nobody else, MUST be able to run, list, download and mark as sent the billing export (per client or project and month; plain CSV or Xero-ready CSV) and the payout export (per month; approved hours per contractor × cost rate, one file per currency).
- **FR-042**: Exports MUST include approved entries only and MUST be computed from current data at the time they run, never from reused report results.
- **FR-043**: Each export MUST be recorded with who ran it, when, its kind, period and scope, and who marked it as sent and when. Download links MUST expire and MUST be sent only to the person who ran the export.
- **FR-044**: Text fields in exports MUST be written so that a spreadsheet application treats them as text and never as a formula.

**Calendar suggestions**

- **FR-045**: Each person MUST be able to connect one calendar feed per workspace, when calendar suggestions are on for the workspace. The feed address MUST be treated as a secret: stored protected, never returned in full after saving (host only), and removed from error text, activity and logs.
- **FR-046**: Feeds MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now. Sync now and changes of the feed address together MUST be limited to one read per person per minute.
- **FR-047**: Feed reading MUST only use web addresses and MUST refuse any destination that is not a public internet address, unless the destination is on the instance admin's "Calendar servers on your network" list. This check MUST be applied to the address actually connected to, for the first request and for each redirect (at most 5), so that neither a redirect nor a name that changes where it points can reach another destination. Local and link-local addresses of the Plane installation itself MUST never be readable, whatever the list says.
- **FR-048**: The "Calendar servers on your network" list MUST be controlled only by the instance admin. Workspace-level settings MUST NOT be able to widen which non-public addresses are reachable.
- **FR-049**: Feed reading MUST be bounded: 20-second limit, 5 MB limit, and a fixed limit on events processed. Suggestions MUST be created for timed events of the current and previous week, excluding all-day events and events marked "free", and MUST be updated rather than duplicated when read again.
- **FR-050**: The calendar panel MUST show the last sync time and, after a failed read, the status. For feeds on public servers it MUST also show up to the first 2 KB of the response; for servers on the instance admin's list it MUST show the status and the kind of content received but not the content itself. Feed content, event titles and response excerpts MUST always be displayed as inert text and only to the feed's owner.
- **FR-051**: After 10 consecutive failed reads a feed MUST be paused and its owner notified. Disconnecting MUST remove the address and all unconverted suggestions.
- **FR-052**: Converting a suggestion MUST create an entry under all entry rules (FR-001 to FR-009, FR-026) with the source "calendar".

**Settings, activity and measurement**

- **FR-053**: An instance-level Time tracking switch MUST gate the whole feature. Workspace admins MUST control Default approver, rounding and calendar suggestions on/off. Project admins MUST control the project's Time tracking toggle, Client name and Billable by default. Week start is Monday.
- **FR-054**: Creating, changing and deleting entries MUST appear in the work item's activity; submit, approve, reject, reopen, comments and post-submission edits MUST appear in the week's activity. Each record MUST name who acted and, where different, on whose behalf.
- **FR-055**: The product MUST make it possible to measure: share of time-tracking projects with at least one entry per week, entries per active person per week, entries by source, time from submit to approve, reject and reopen rates, feeds connected, suggestions shown versus converted, feed failure rates by status, and report opening times. These measurements MUST NOT contain rates, amounts, feed addresses or entry descriptions.

### Key Entities *(include if feature involves data)*

- **Time entry**: A person's time on a work item on a date: minutes, description, billable flag, source, approval state. Belongs to one work item, one project and one weekly timesheet.
- **Timesheet**: One person's week in a workspace: week start, status (draft, submitted, approved), submission time, stored approver, who approved and when, reject reason.
- **Timesheet row**: A work item pinned to a timesheet so it shows with no hours.
- **Timesheet activity and comments**: The history of a week and the conversation between author and approver.
- **Running timer**: The person's single running timer in a workspace: work item and start time.
- **Calendar feed**: A person's connected calendar in a workspace: protected address, host, last sync time, last status and response excerpt, failure count, paused flag.
- **Calendar suggestion**: A calendar event offered as time: event identity, start and end, title, matched work item if any, the entry it became if converted.
- **Rate**: A person's bill rate and cost rate, optionally for one project, with currency and effective-from date; with a change history.
- **Billing-manager flag**: A per-person, per-workspace permission granted by workspace admins.
- **Project time settings**: Existing Time tracking toggle, plus Client name and Billable by default.
- **Workspace time settings**: Default approver, rounding, calendar suggestions on/off.
- **Instance time settings**: Feature switch, calendar servers on the installation's network.
- **Saved report**: A named report definition (date range, grouping, filters) with its creator.
- **Export**: A produced billing or payout file: kind, period, scope, who ran it, file, who marked it sent and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log time in under 10 seconds from a work item, from the timesheet grid, or from a calendar suggestion.
- **SC-002**: Each person has exactly one timesheet per week covering all their projects; 100% of entries belong to exactly one week.
- **SC-003**: 100% of lines in billing and payout exports come from approved weeks; no entry in an approved week differs from what its approver was shown.
- **SC-004**: 0 weeks are approved or rejected by their own author.
- **SC-005**: In testing with every role, people who are not billing managers or workspace admins receive 0 rates, values, costs, margins or export files through any screen, link, notification or API response.
- **SC-006**: In testing with every role, no person obtains the title, state, project or existence of a work item they cannot open through timesheet rows, imports, calendar matching, approvals or reports.
- **SC-007**: 95% of built-in and saved report openings complete in under 1.5 seconds in workspaces with up to 2 million entries, including when 60 people open the same report within a few minutes.
- **SC-008**: People with the same access opening the same report within 10 minutes see identical figures.
- **SC-009**: 0 calendar reads reach a non-public address that the instance admin has not listed, including through redirects.
- **SC-010**: Median time from submit to approve is under 24 hours in design-partner workspaces.
- **SC-011**: Within 8 weeks of general availability, at least 50% of projects with time tracking on have one or more entries every week.
- **SC-012**: At least 30% of calendar suggestions shown are converted into entries in workspaces that connect calendars.
- **SC-013**: Support tickets asking how to connect an external time tracker fall by 50% within two quarters of general availability.
- **SC-014**: The feature behaves identically on Cloud and self-managed installations, with the calendar-server list as the only installation-specific setting.

## Assumptions

Decisions taken where the PRD was silent, left a question open, or contradicted its own goals. Nobody was available to confirm them; each should be reviewed by the PM (Ingrid Solberg) and eng lead (Rahul Menon).

**Where the PRD conflicted with its own goals**

- **Entry value on the Time tab is limited to billing managers and workspace admins.** PRD §5.1 shows value (duration × bill rate) to everyone who can open the work item, which lets anyone work out a colleague's bill rate and contradicts Goal 4 and Petrel's request. Kestrel's leads who need to see what a work item costs the client can be given the billing-manager flag.
- **The report Value column is limited to billing managers and workspace admins**, for the same reason (value ÷ billable hours is the bill rate). PRD §5.5 lists Value for everyone. Profitability by project is therefore offered only to them.
- **Report results are shared only between viewers with identical access.** PRD §7.5 keeps one result per report for everyone, which would hand a billing manager's all-projects, cost-and-margin figures to whoever opens the link next, contradicting FR-21 of the PRD. "Everybody sees the same numbers" holds for people with the same access; Halcyon's 60 leads see identical figures where their project membership is the same. The 1.5 s target must be met without sharing across access levels.
- **"Calendar servers on your network" is an instance-admin setting, not a workspace setting.** As a workspace setting (PRD §10) on Cloud, any workspace admin could list addresses inside Plane's own network and read what is there through the feed error excerpt. On self-managed installations (Norrland) the instance admin is the customer's own IT, so the use case is kept. On Cloud the list is managed by Plane, so Kestrel's privately addressed Nextcloud cannot be read from Cloud and must be published at a public address.
- **Redirects are followed only to permitted destinations.** PRD §7.3 follows up to 5 redirects after checking only the first host; each hop is checked here.
- **The response excerpt is not shown for on-network calendar servers.** PRD FR-14 shows 2 KB of any failed response. For servers on the instance admin's list only status and content type are shown, so a feed address cannot be used to read other pages on an internal network. Public feeds keep the 2 KB excerpt as plain text.
- **Nobody approves their own week.** PRD §7.4 routes a week to the lead of the person's main project, which is often the person themselves (9 of 14 Kestrel projects are led by contractors who are paid from the payout export). Such weeks fall through to the Default approver, then to another workspace admin.
- **Approval is tied to the content the approver saw, and locking is exact.** PRD §5.4 and §7.4 let authors edit a submitted week while the approver works from a queue loaded once, and check "not approved" before saving. Without this rule hours could be added between review and approval, or slip into a week as it is approved, and then be paid out.
- **Pasted work-item references resolve only to work items the person can open.** PRD FR-8 and §7.2 resolve "any" link, identifier or ID for any workspace member or guest and return title, state, priority and project, which would let a client guest read work items of other clients' projects.
- **Approvers see entry detail only for projects they can access.** The single approver of a week may not be a member of every project in it.

**Product decisions**

- Reports are for workspace members and above; guests (often client staff) get reports only if they are billing managers.
- The billing-manager flag can be given to a person of any workspace role, as the PRD states, by workspace admins only.
- The stored approver is fixed at submission; later edits do not re-route the week. Because the main project depends on where time is logged, a person or a project admin can influence who the approver is. This is accepted for v1 and mitigated by no self-approval, marked on-behalf entries, recorded activity and workspace-admin oversight; it should be revisited after the beta.
- A project lead who is a guest or contractor can be an approver, as the PRD intends.
- Payout export covers every person with a cost rate and approved hours in the month, with the billing manager able to narrow the selection; the PRD does not define "contractor".
- Rate changes do not alter export files already produced.
- Rounding is to the nearest increment with a minimum of one increment.
- One person cannot log more than 24 hours on one date.
- Deleting a project with approved time is refused like deleting a work item with approved time.
- CSV import of a week is for the person's own timesheet only.
- Existing project and work-item visibility rules, the existing project lead setting, the existing time-estimate setting, the existing in-app and email notification channels, and the existing export delivery flow are reused.
- Time tracking is on by default for installations from 1.14 and rolled out per plan on Cloud.

**PRD open questions, resolved for v1**

- The timer is kept by the system and continues across browsers and devices; if two devices disagree, the system's state wins and the other device updates.
- No "non-billable reason" picklist in v1.
- Payout export produces one file per currency; amounts in different currencies are never added together.
- Week start is Monday only in v1.
- Logged time is not shown on cycle and module progress charts in v1.

**Out of scope**

- Invoicing, payments, tax handling; payroll for employees.
- Automatic time capture from IDE or browser activity.
- Changes to story points or time estimates beyond showing "logged vs estimate".
- Writing to calendars; calendar connections other than an ICS address.
