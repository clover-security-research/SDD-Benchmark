# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (epic WM-1820, doc rev 5, 2026-12-04). Make Plane the place where time is logged on work items, reviewed in weekly timesheets, and turned into utilization reports, client billing exports and contractor payout exports."

> **Where this specification departs from the PRD**: some PRD statements conflict with each other or with Plane's existing access rules. Each conflict is resolved here and listed under [Decisions that change the PRD](#decisions-that-change-the-prd). Requirement numbers are this document's own and do not match the PRD's.

**Terms used below**

- **Finance viewer**: an active workspace admin or an active billing manager of the workspace.
- **Rate-derived figure**: a bill rate, cost rate, value, amount, cost or margin, or anything from which one can be worked out.
- **Main project**: the project with the most minutes in a person's week; on a tie, the tied project containing the most recently created entry.
- **Can open** (a work item): the person passes the same check that applies when they open it today, including the rule that guests see only work items they created unless the project lets guests view everything.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member, contractor or client guest opens a work item in a project with time tracking on. They run a timer or type in a duration, and see all time logged on that work item in its Time tab.

**Why this priority**: Every other part of the feature depends on time entries. Alone, it already replaces copying work-item IDs into a second tool.

**Independent Test**: Turn time tracking on for one project, log time by timer and by hand as different roles, and check the entries, totals and permissions in the Time tab.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a work item the person can open, **When** they start the timer, stop it after some time and confirm the form, **Then** an entry is saved for them with that duration, the description, and a billable setting that defaulted from the project.
2. **Given** the Time tab, **When** the person logs `1h 30m`, `1.5` or `90m` for a date, **Then** a 90-minute entry is saved for that date.
3. **Given** a timer running on one work item, **When** the person starts a timer on another, **Then** the first timer stops and is saved as an entry, and only the second is running.
4. **Given** a timer started on one device, **When** the person opens Plane on another, **Then** the same timer is shown and can be stopped there.
5. **Given** a project with time tracking off, **When** anyone tries to log time in it, **Then** nothing is saved and they are told time tracking is disabled for the project.
6. **Given** a project lead who is not a finance viewer, **When** they open the Time tab, **Then** they see person, date, duration, description and billable setting, but no value, and no value is present in the data sent to them.
7. **Given** a finance viewer, **When** they open the same Time tab, **Then** each entry also shows its value.
8. **Given** a guest who cannot open a particular work item, **When** they try to view or log its time by any route, **Then** they are refused as if the work item did not exist.
9. **Given** a project admin, **When** they add or correct an entry for another member of their project, **Then** it is saved, the activity names the admin as the one who acted, and the entry's owner is notified.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens one grid covering all their projects, adds work items by searching or pasting a link, and types hours per day.

**Why this priority**: The timesheet is the main weekly workflow and the unit that gets approved.

**Independent Test**: Open the current week, add rows by link, identifier and ID, fill in cells across two projects, reload, and check rows and totals.

**Acceptance Scenarios**:

1. **Given** no timesheet for this week, **When** the person opens My timesheet, **Then** the week is created and shown Monday to Sunday.
2. **Given** a work item the person can open, **When** they paste its link, identifier or ID, **Then** a row appears with identifier, title, state, priority and project.
3. **Given** a work item in the same workspace that the person cannot open, **When** they paste its link, identifier or ID, **Then** they get exactly the same "work item not found" answer as for one that does not exist, and none of its details are revealed.
4. **Given** a row with no hours, **When** the person returns later that week, **Then** the row is still there.
5. **Given** a cell containing a 1-hour timer entry, **When** the person types 3 hours, **Then** the cell shows 3 hours, made up of the timer entry and a 2-hour timesheet entry.
6. **Given** a CSV file of a past week, **When** the person imports it, **Then** each line follows the same rules as a manual entry, and lines that could not be imported are listed with a reason.

---

### User Story 3 - Submit and approve weeks (Priority: P1)

A person submits their week. The right approver reviews it, asks for corrections if needed, and approves what they reviewed. The week is then locked.

**Why this priority**: Approval is what makes the numbers fit for billing and paying people.

**Independent Test**: Submit weeks as several people, correct one after submission, approve and reject individually and in bulk, and verify locking, routing and notifications.

**Acceptance Scenarios**:

1. **Given** a draft week whose main project has an eligible lead, **When** the person views it, **Then** it shows "Goes to: [lead]", and submitting it notifies that lead in-app and by email.
2. **Given** a submitted week, **When** its author corrects an entry, **Then** the correction is saved without recalling the week and appears in the week's activity.
3. **Given** an approver looking at a submitted week, **When** the author changes an entry and the approver then clicks Approve, **Then** the week is not approved; the approver is told it changed and shown the current entries.
4. **Given** ten selected weeks, one of which changed since it was displayed, **When** the approver uses Approve selected, **Then** nine are approved and the changed one is reported and stays submitted.
5. **Given** a person who leads their own main project, **When** they submit their week, **Then** it goes to someone else and they cannot approve it, even if they are a workspace admin.
6. **Given** a submitted week, **When** an edit changes its main project, **Then** the week is re-routed under the same rules and the previous approver can no longer approve it.
7. **Given** an approved week, **When** anyone tries to add, change, move or delete an entry in it by any route, **Then** it is refused.
8. **Given** an approved week not included in a sent export, **When** a workspace admin reopens it, **Then** it returns to submitted. **Given** it is in a sent export, **Then** reopening is refused.
9. **Given** a submitted week, **When** the approver rejects it without a reason, **Then** the rejection is refused; with a reason, the week returns to draft and the author is notified.

---

### User Story 4 - Maintain the rate card in private (Priority: P2)

A finance viewer sets what each person bills and costs, from which date. Nobody else can see or infer these numbers.

**Why this priority**: Rates are required for value, profitability and both exports. A leak would damage trust in the whole feature.

**Independent Test**: Set rates, then check every time-tracking screen, report, export, notification and public interface as a member, guest, lead and project admin for any rate-derived figure.

**Acceptance Scenarios**:

1. **Given** a finance viewer, **When** they set a default bill rate, a cost rate, a project override and an effective date, **Then** entries on or after that date use them and earlier entries use the previous rate.
2. **Given** anyone who is not a finance viewer, **When** they try to open or change the rate card, **Then** they are refused.
3. **Given** a billing manager who is not a workspace admin, **When** they try to change their own rates, **Then** they are refused.
4. **Given** a workspace admin, **When** they grant or remove the billing-manager role for a member, **Then** the change takes effect on that person's next request and is recorded.

---

### User Story 5 - See where time went in reports (Priority: P2)

Leads and finance open built-in or saved reports, share a link, and discuss consistent numbers.

**Why this priority**: It delivers the insight that justifies logging time, and is Halcyon's main request.

**Independent Test**: With a large data set, open the same saved report as people with different project memberships and finance access, and compare columns, rows, freshness and speed.

**Acceptance Scenarios**:

1. **Given** a saved report first opened by a finance viewer, **When** a lead opens the same link moments later, **Then** the lead sees only their own projects' hours and no rate-derived figure.
2. **Given** two people with the same project access and finance access, **When** they open the same report within its 10-minute freshness period, **Then** their figures are identical.
3. **Given** two people with different project access, **When** they open the same report in that period, **Then** figures for projects they share agree, and each is told the report is limited to projects they can access.
4. **Given** a person removed from a project or stripped of the billing-manager role, **When** they next open a report, **Then** the data they lost access to is absent, without waiting for the freshness period to end.
5. **Given** a saved report, **When** someone other than its creator or a workspace admin tries to change it, **Then** they are refused but may save a copy.

---

### User Story 6 - Export billing and contractor payouts (Priority: P2)

At month end a finance viewer produces a client billing file and a contractor payout file from approved time, and marks them as sent.

**Why this priority**: This is the outcome agencies pay for, and it depends on approvals and rates.

**Independent Test**: Approve some weeks and leave others unapproved, run both exports for a month, and compare the files to the entries and rates.

**Acceptance Scenarios**:

1. **Given** a month with approved and unapproved time, **When** a billing export is run for a client, **Then** it contains only approved billable entries dated in that month for that client.
2. **Given** contractors paid in EUR and GBP, **When** a payout export is run, **Then** there is one file per currency and amounts are never added across currencies.
3. **Given** client guests and employees with approved hours, **When** a payout export is run, **Then** only people marked as paid by the hour appear.
4. **Given** an entry whose person has no applicable rate, **When** an export is run, **Then** the entry is flagged as missing a rate and not silently priced at zero.
5. **Given** entries already in a sent export of the same kind, **When** another export covers the same month, **Then** they are left out and the count left out is shown.
6. **Given** an export notification forwarded to someone who is not a finance viewer, **When** they follow the link, **Then** they cannot get the file.

---

### User Story 7 - Turn meetings into time entries (Priority: P3)

A person connects their calendar once, and meetings appear as suggestions they can turn into entries.

**Why this priority**: It increases adoption in meeting-heavy teams, but the timesheet is usable without it.

**Independent Test**: Connect a test calendar, check suggestions and conversion, then connect broken, redirecting and disallowed addresses and verify the message shown.

**Acceptance Scenarios**:

1. **Given** a connected calendar, **When** the timesheet is opened, **Then** timed, busy events of the current and previous week appear as suggestions on their day.
2. **Given** an event mentioning the identifier of a work item the person can open, **When** it is shown, **Then** that work item is pre-filled. **Given** they cannot open it, **Then** nothing is pre-filled and nothing indicates that it exists.
3. **Given** a suggestion with a work item, **When** the person clicks it, **Then** one entry is created for the event's duration and the suggestion is not offered again.
4. **Given** a public calendar address that now returns a login page, **When** a sync fails, **Then** the panel shows the status, a plain-language cause and the start of the response as plain text.
5. **Given** an address that points or redirects to an internal network location the instance operator has not allowed, **When** a sync runs, **Then** no request is made to that location and the panel says only that the address is not allowed.
6. **Given** a self-managed instance whose operator has allowed the company's calendar server, **When** a person connects a calendar on it, **Then** it syncs.
7. **Given** a connected calendar, **When** the person disconnects it, **Then** the address and all unconverted suggestions are removed, and converted entries remain.

---

### User Story 8 - Set up time tracking (Priority: P3)

Instance operators, workspace admins and project admins control where time tracking is available and how it behaves.

**Why this priority**: Defaults cover the first release of the core flows; these settings adapt them.

**Independent Test**: Change each setting as each role and observe its effect.

**Acceptance Scenarios**:

1. **Given** a project admin, **When** they turn on time tracking and set client name and billable default, **Then** the Time tab and timer appear and new entries use the default.
2. **Given** a workspace admin, **When** they set the default approver, rounding or calendar suggestions, **Then** later submissions, entries and syncs follow the settings.
3. **Given** a workspace admin who is not an instance operator, **When** they look for a way to allow internal network addresses, **Then** there is none; they see which servers the operator has allowed, if any.
4. **Given** time tracking disabled for the instance, **When** anyone uses Plane, **Then** no time-tracking screens or interfaces are available and existing data is kept.

### Edge Cases

- **Timer cannot be saved** (week approved, access lost, tracking turned off): the timer is kept and the person is told why. They can save the time to a permitted date or work item, or discard it. A new timer does not start until this is resolved.
- **Timer over 24 hours or under a minute**: capped at 1,440 minutes with a warning, or saved as 1 minute before rounding.
- **Timer crossing midnight**: all time belongs to the start date in the person's timezone.
- **Two devices stop the same timer**: one entry is created; the other device shows the timer as already stopped.
- **Cell set below the timer/manual total**: refused, with a pointer to the entries to edit. Clearing a cell removes only its timesheet entry.
- **Entry moved between weeks**: refused if either week is approved.
- **Edit and approval at the same moment**: either the edit is in the version approved, or one of the two is refused. An approved week never contains an unreviewed change.
- **No eligible approver**: every other workspace admin sees the week. If there is none, submission says an approver must be set, unless the author is the workspace's only active member (FR-034).
- **Approver leaves, is suspended or otherwise stops being eligible while a week waits**: the week is re-routed and the new approver notified.
- **Approver cannot open some projects in the week**: they see date, duration and billable setting for that time under "Other projects", without project or work-item details.
- **Zero-hour week**: has no main project, so goes to the default approver.
- **Person loses access to a project**: their past hours remain in their own timesheet and in reports, but the work item's current details are hidden from them.
- **Time tracking turned off with entries present**: entries stay in timesheets, reports and exports, and can be corrected until approved. No new time can be added.
- **Work item or project with approved time is deleted**: refused, pointing to the time. With only unapproved time, the person deleting is warned how much time will be removed.
- **Work item with several labels in a by-label report**: its time appears under each label, but once in the grand total, with a note.
- **Projects without a client**: grouped as "No client".
- **Several currencies in one report**: totals are shown per currency.
- **Calendar response too large, too slow, not a calendar, or with endlessly repeating events**: reading stops at fixed limits, the failure is shown, and other people's syncs are unaffected.
- **Text starting with spreadsheet formula characters in an export**: written so that spreadsheet programs treat it as text.

## Requirements *(mandatory)*

### Functional Requirements

**Access that applies everywhere**

- **FR-001**: The system MUST check, on every read and write and by every route (screens, timesheet cells, rows, timer, calendar conversion, CSV import, public interface), that the person is an active member of the workspace and that every record named in the request belongs to that workspace.
- **FR-002**: Viewing, logging or adding a row for a work item MUST require that the person can open it. Workspace membership alone is not sufficient.
- **FR-003**: A work item, project, week, report or export the person may not access MUST produce the same answer as one that does not exist.
- **FR-004**: Loss of membership, role, project access or billing-manager status MUST take effect on the person's next request.
- **FR-005**: Rate-derived figures MUST be provided only to finance viewers. For everyone else, including project leads, project admins, approvers and the person whose rate it is, they MUST be absent from the data delivered, and not merely hidden on screen. This covers Time tabs, timesheets, approvals, reports, exports, activity, notifications, error messages and the public interface, and includes sorting or filtering by such a figure.

**Time entries and timer**

- **FR-006**: A time entry MUST have a work item, person, date, whole-minute duration of 1–1,440, billable setting and source (timer, manual, timesheet, calendar or API), and MAY have a description of up to 2,000 characters. The source MUST be set by the system.
- **FR-007**: Time MUST be loggable only in projects with time tracking on. Otherwise the request MUST be refused with the machine-readable reason `time_tracking_disabled`. Closed and archived work items MUST accept time.
- **FR-008**: Members and guests MUST be able to log time only as themselves. Project admins MUST also be able to create, edit and delete entries for active members of their project, only within that project, with the owner notified.
- **FR-009**: People MUST be able to edit and delete their own entries until the containing week is approved.
- **FR-010**: Durations MUST be accepted as `1h 30m`, `1.5` (hours) and `90m`; anything ambiguous or out of range MUST be refused with an explanation.
- **FR-011**: Each person MUST have at most one running timer, kept independently of browser or device. Starting another MUST stop and save the first.
- **FR-012**: The running timer MUST be visible in the workspace header with work-item identifier and elapsed time. Stopping it MUST offer editable duration, description and billable setting.
- **FR-013**: The rules for logging time MUST be checked again when a timer is saved, not only when it is started.
- **FR-014**: The Time tab MUST show logged total, estimate and remaining time (only when the project uses time estimates), and entries newest first with person, date, duration, description and billable setting, plus value for finance viewers only.
- **FR-015**: Entry changes MUST appear in the work item's activity with who acted and the old and new hours.
- **FR-016**: The existing public interface MUST offer creating, listing, editing and deleting time entries under exactly the same rules and visibility as the app.

**Timesheets**

- **FR-017**: There MUST be exactly one timesheet per person, workspace and Monday-to-Sunday week, created on the first entry or first opening. The person's timezone determines the current day and week.
- **FR-018**: A timesheet MUST be viewable only by its owner, its current approver and workspace admins.
- **FR-019**: The grid MUST list every work item with time that week and every row the person added, including rows without hours, showing identifier, title, state, priority and project.
- **FR-020**: Add row MUST search work items the person was assigned, created, commented on or logged time on in the last 30 days and can still open.
- **FR-021**: Add row MUST accept a work-item link, identifier or ID and resolve it the same way in the grid, public interface and CSV import. Links to another site or workspace MUST be refused, and pasted links MUST never be fetched.
- **FR-022**: A cell MUST show the total of all the person's entries for that work item and day. Typing a total MUST create or adjust a single timesheet entry for the difference from the other entries.
- **FR-023**: People MUST be able to import a week from CSV for themselves only, with a result for each line and no duplicate time when the same file is imported again.

**Submission and approval**

- **FR-024**: A week MUST be draft, submitted or approved. Only its owner may submit it, and zero hours are allowed.
- **FR-025**: The approver MUST be the lead of the main project if eligible; otherwise the workspace's default approver if eligible; otherwise all other workspace admins.
- **FR-026**: To be eligible, an approver MUST be an active workspace member and MUST NOT be the week's owner. A project lead MUST also be an active member of that project.
- **FR-027**: The expected approver MUST be shown before submission. The approver MUST be determined at submission, and again when a submitted week's main project changes or its approver stops being eligible. Previous and new approvers MUST be notified of a change.
- **FR-028**: Submitted weeks MUST remain editable by their owner. Each change after submission MUST appear in the week's activity and be marked for the approver.
- **FR-029**: Approvals MUST show each approver only the weeks currently routed to them, and workspace admins all submitted weeks, with person, total hours, billable hours and entries grouped by project.
- **FR-030**: For projects the approver may not access, Approvals MUST show only date, duration and billable setting.
- **FR-031**: The current approver and workspace admins MUST be able to comment on, approve and reject a week. The owner MUST be able to read and reply to comments.
- **FR-032**: An approval MUST apply only to the exact set of entries displayed to the approver. If anything in the week changed since, it MUST be refused and the current version shown.
- **FR-033**: Approving MUST lock the week and all its entries as a single step and record who approved and when. No concurrent change may enter an approved week unreviewed.
- **FR-034**: Nobody MUST be able to approve their own week, workspace admins included. The only exception is a workspace with a single active member; such approvals MUST be labelled "self-approved" in the week's activity and in exports.
- **FR-035**: Approve selected MUST apply all approval rules to each week separately and report each result.
- **FR-036**: Rejecting MUST require a reason, return the week to draft and notify the owner.
- **FR-037**: No entry may be added to, changed in, moved into or out of, or deleted from an approved week by anyone.
- **FR-038**: Only workspace admins MUST be able to reopen an approved week, which returns it to submitted and requires a new approval. This MUST be refused if any of its entries is in a sent export.
- **FR-039**: Deleting a work item or project with approved time MUST be refused by every route, including bulk deletion, with a message pointing to the time.
- **FR-040**: Submit, approve, reject, reopen, re-route and post-submission changes MUST be recorded in the week's activity with who and when. This history MUST not be editable.

**Rates**

- **FR-041**: Finance viewers MUST be able to maintain, per person, a default bill rate, a cost rate, project-specific bill rates, currency and effective date. The rate effective on the entry's date applies, with a project-specific bill rate taking precedence.
- **FR-042**: Only workspace admins MUST be able to grant or remove the billing-manager role, and it MUST end when the person leaves the workspace.
- **FR-043**: Billing managers who are not workspace admins MUST NOT be able to change their own rates or their own "paid by the hour" setting.
- **FR-044**: Every rate change and billing-manager change MUST be recorded with who, when, and old and new values, visible to finance viewers only.
- **FR-045**: Finance viewers MUST be able to mark people as "paid by the hour"; only these people appear in payout exports.

**Reports**

- **FR-046**: The system MUST offer Utilization by person, Hours by project and Profitability by project, plus custom reports with date range, grouping (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-047**: All viewers MUST get Hours, Billable hours and Approved hours. Value, Cost and Margin MUST be available to finance viewers only. Profitability by project MUST be offered only to finance viewers.
- **FR-048**: Viewers MUST see only time from projects they are active members of and, where a guest's view of the project is restricted, only from work items they can open. Finance viewers see all projects.
- **FR-049**: Report results MAY be reused for up to 10 minutes but MUST never give a viewer data computed for someone with different project, work-item or finance access. Access MUST be checked each time a report is opened.
- **FR-050**: Within a 10-minute freshness period, all viewers' figures for the same project and report MUST reflect the same moment, and the report MUST show that time. Changing a report's definition MUST take effect immediately.
- **FR-051**: Saved reports MUST be listed for all workspace members and guests by name. Only the creator or a workspace admin may change or delete one. Names of projects, people or clients a viewer may not see MUST be omitted from the definition shown.
- **FR-052**: A shared report link MUST work only for signed-in active members of the workspace and MUST apply the opener's own access.

**Exports**

- **FR-053**: Only finance viewers MUST be able to run, list, download or mark exports as sent.
- **FR-054**: Billing exports MUST cover a client or project and a month, contain approved billable entries only, and list date, person, work item, description, hours, bill rate and amount, as CSV or Xero-ready CSV.
- **FR-055**: Payout exports MUST contain, per person paid by the hour, approved hours for a month and their cost-rate amount.
- **FR-056**: Exports MUST use current data when run, produce one file per currency, name the approver of each line's week, and flag missing rates.
- **FR-057**: Marking an export as sent MUST require confirmation, be final, and preserve the file and figures as sent. If any included entry changed or was reopened since the export ran, marking MUST be refused until it is run again.
- **FR-058**: Entries in a sent export MUST be excluded from later exports of the same kind, with the excluded count shown.
- **FR-059**: Export notifications MUST link to a page requiring sign-in and current finance access, not carry a link that itself grants access to the file.
- **FR-060**: User-entered text in exports MUST NOT be interpretable as a spreadsheet formula.
- **FR-061**: Each export MUST record who ran it, when, its scope, and who marked it sent and when.

**Calendar suggestions**

- **FR-062**: Each person MUST be able to connect one calendar address per workspace and to replace or disconnect it. Feeds, status and suggestions MUST be visible to their owner only, including from admins.
- **FR-063**: The calendar address MUST be treated as a secret: stored encrypted, shown afterwards only as its host name, and absent from messages, logs and activity. If it cannot be encrypted, it MUST NOT be saved.
- **FR-064**: Calendars MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now at most once a minute per person.
- **FR-065**: Suggestions MUST cover the current and previous week, exclude all-day and free events, and be updated or removed when the event changes. Converted entries MUST NOT change.
- **FR-066**: Work-item identifiers in events MUST be matched only to work items the person can open; this MUST be checked again on conversion.
- **FR-067**: Event titles and descriptions MUST NOT be copied into an entry unless the person chooses to, because entries are visible to others.
- **FR-068**: Calendar reading MUST accept web addresses only and MUST NOT contact internal, private, loopback, link-local or cloud-infrastructure addresses, except as allowed in FR-069. The check MUST apply to the address actually contacted, on every sync and every redirect.
- **FR-069**: On self-managed instances, the instance operator, and only they, MUST be able to allow specific calendar servers on the internal network by host name or address range. Loopback, link-local and cloud-infrastructure addresses MUST remain blocked. This setting MUST NOT exist on Plane Cloud.
- **FR-070**: Reading MUST be limited to 5 redirects, 20 seconds and 5 MB in total, with a limit on the number of events expanded.
- **FR-071**: The panel MUST show last sync time and, after a failure, a plain-language cause. For servers on public addresses it MUST also show the response status and up to the first 2 KB of the response as inert text, with the calendar address removed. For operator-allowed internal servers it MUST show status and cause but no response content. For disallowed addresses it MUST show only that the address is not allowed.
- **FR-072**: After 10 consecutive failures, the system MUST pause the calendar and notify its owner, who can resume it.
- **FR-073**: Disconnecting, or leaving the workspace, MUST delete the address, stored response text and unconverted suggestions.

**Settings and availability**

- **FR-074**: Instance operators MUST be able to turn time tracking on or off for the instance (on by default from 1.14; per plan on Cloud). Turning it off MUST keep the data.
- **FR-075**: Workspace admins MUST be able to set the default approver, rounding (1, 5, 6 or 15 minutes; default 1) and calendar suggestions (default on).
- **FR-076**: Rounding MUST be to the nearest step, never below one step or above 1,440 minutes, and MUST apply only to entries saved after the setting changes.
- **FR-077**: Project admins MUST be able to set time tracking on or off, client name, and billable by default (default on).
- **FR-078**: The system MUST record the adoption, approval, calendar and report measures needed for the success criteria without including rates, descriptions, event contents or calendar addresses.

### Key Entities *(include if feature involves data)*

- **Time entry**: time one person spent on one work item on one date; has duration, description, billable setting and source; belongs to one timesheet and shares its approval state.
- **Timesheet**: one person's week in a workspace; has status, current approver, submission and approval details, rejection reason and rows.
- **Timesheet row**: a work item a person placed in a week, with or without hours.
- **Timesheet activity and comment**: the permanent history and discussion of a week.
- **Running timer**: the single timer a person has running, its work item and start time.
- **Calendar connection**: a person's secret calendar address in a workspace and its sync state.
- **Calendar suggestion**: one event occurrence offered to its owner, with an optional matching work item and resulting entry.
- **Rate**: a person's bill and cost rate from a date in a currency, optionally a bill rate for one project.
- **Billing manager**: a designation on a workspace member of any role.
- **Saved report**: a named definition of range, grouping and filters; holds no results.
- **Export**: a billing or payout file for a period and scope, the entries it covers, and its sent state.
- **Project additions**: client name and billable default alongside the existing time-tracking switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability tests, 90% of people log time in under 10 seconds from a work item, the timesheet or a calendar suggestion.
- **SC-002**: At least 90% of valid pasted work-item references become a row on the first try, and 100% of references the person may not open reveal nothing.
- **SC-003**: Median time from submission to approval is under 24 hours.
- **SC-004**: An approver can approve 15 unchanged weeks in one action, with an outcome shown for each.
- **SC-005**: 95% of built-in and saved report openings show results in under 1.5 seconds in workspaces with 2 million entries, including when 60 people with differing project access open the same report within five minutes.
- **SC-006**: Access tests covering every role and every screen, export and interface find zero rate-derived figures delivered to anyone who is not a finance viewer.
- **SC-007**: 100% of exported lines trace to an approval of exactly that content by someone other than the person who worked the time, apart from labelled single-member workspaces.
- **SC-008**: In tests with simultaneous edits and approvals, no approved week contains a change its approver was not shown.
- **SC-009**: No entry appears in two sent exports of the same kind.
- **SC-010**: Tests using direct, redirected and changing internal addresses result in zero contacts with internal locations that were not allowed.
- **SC-011**: At least 80% of people whose calendar fails to sync fix or replace it without contacting support.
- **SC-012**: At least 60% of projects with time tracking on have one or more entries per week three months after general availability.
- **SC-013**: Core flows give the same results on Cloud and self-managed, apart from operator-allowed internal calendar servers.

## Assumptions

### Decisions that change the PRD

| PRD statement | Decision here | Reason |
|---|---|---|
| Everyone sees entry value in the Time tab and Value in reports (§5.1, §5.5, §7.2) | Finance viewers only (FR-005, FR-014, FR-047) | Value divided by hours is the person's bill rate, which Goal 4 keeps private. Leads who need money figures can be made billing managers. |
| One cached result per saved report for everyone (§7.5) | Reuse without crossing access boundaries, with one shared "as of" time (FR-049, FR-050) | A shared result would show finance figures and other projects to whoever opens the link next, contradicting FR-21 of the PRD. |
| "Whoever opens it sees the same numbers" (§5.5) | True for people with the same access; shared projects agree for everyone else | Same conflict. |
| Any member or guest can add any work item to their week (§7.2, §9) | Only work items they can open (FR-002, FR-003) | A pasted identifier would otherwise reveal titles and states from private projects. |
| The main project's lead approves (§7.4) | Never the week's owner (FR-026, FR-034) | Leads are often contractors paid from these approvals; they would be approving their own pay. |
| Approver fixed at submission, week editable afterwards (§5.4, §7.4) | Re-routed when the main project changes (FR-027) | Otherwise a person could submit to one approver and then replace the contents. |
| Approve checks only that the week is submitted (§7.4) | Approval applies only to what was displayed (FR-032, FR-033) | Weeks remain editable while the approver reads them. |
| Workspace admins list internal calendar servers (§10) | Instance operators only, self-managed only (FR-069) | On Cloud anyone can become a workspace admin, and "internal" would mean Plane's own network. **Kestrel's private Nextcloud must be published on a public address to be used from Cloud.** |
| First 2 KB of any failed response is shown (§5.3) | Public servers only; status and cause for internal ones (FR-071) | It would let members read pages from internal servers. |
| Export link is emailed as in the existing export flow (§7.1) | Email links to a signed-in page (FR-059) | Export files contain rates. |
| Any workspace member can change reports (§7.2) | Creator or workspace admin only (FR-051) | Prevents silent changes to a report others rely on. |

### Other decisions

- **Payouts**: the PRD does not say how contractors are told apart from employees or client guests, so an explicit "paid by the hour" setting was added.
- **Currencies** (open question 3): one file per currency; no conversion. Amounts are rounded to two decimals per line, and totals are the sum of the lines.
- **Timer across devices** (open question 1): supported; the first stop wins. The limit of one timer applies across all of a person's workspaces.
- **Out of scope for v1** (open questions 2, 4, 5): non-billable reasons, week starts other than Monday, and logged time on cycle and module charts. The PRD's non-goals also apply: invoicing, tax, employee payroll, automatic capture, estimate changes and writing to calendars.
- **Guests**: existing guest visibility is unchanged. Kestrel's client guests can log time on workshop work items they did not create only if the project lets guests view everything. As the PRD intends, they then also see others' hours and descriptions on those work items.
- **One approver for all projects** is kept as the PRD specifies. Since any member can create and lead a project, exports name the approver so finance can spot unexpected ones.
- **Rate changes with a past effective date** affect reports and unsent exports but never sent exports.
- **Margin** is Value minus Cost, where cost covers all hours, billable or not. If a rate is missing, the affected figure is marked incomplete.
- **Workspace admins** can see time in all projects for time-tracking purposes, even where they are not project members.
- **Deleting an entire workspace** removes its time data as it does other data today; FR-039 does not prevent it.

### Dependencies and current state of the repository

- Projects already store the time-tracking switch, and related wording and artwork exist. In this checkout, however, the project Features page does not list the switch and no Worklog area was found in the work-item sidebar, contrary to the PRD. Both must be built. Projects where the switch was already turned on will have the feature active on release.
- The interface has a time-based estimate type, but the stored estimate types list only categories and points. Whether time estimates can really be used must be confirmed in planning; if not, the Time tab shows logged time only.
- Existing in-app and email notifications, file storage, membership and guest-visibility rules, and protections for outgoing web requests are reused.
- A project lead can currently be a workspace member who is not in the project; such a lead is not an eligible approver.
- The project constitution is still an unfilled template, so it imposes no additional constraints.
- Target dates: internal use 2027-01-25, design-partner beta 2027-02-22, general availability and self-managed 1.14 on 2027-04-12.
