# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Time Tracking — Worklogs, Timesheets & Billable Reports' (doc rev 5, 2026-12-04; Jira epic WM-1820): worklogs and a timer on work items, a weekly cross-project timesheet, calendar suggestions from an ICS feed, submit & approve with locked approved weeks, a private rate card, utilization/profitability reports, and billing and contractor-payout exports built from approved time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project that has time tracking turned on. They start a timer from the work-item header, or click **Log time** in the work item's **Time** tab and type a duration and a date. The Time tab shows the totals (logged, estimate, remaining) and the list of entries, newest first.

**Why this priority**: This is the feature behind the existing project toggle and the "Worklog" empty state. Every other part (timesheets, approval, reports, exports) is built on time entries.

**Independent Test**: Turn time tracking on for a project, log time on a work item with the timer and with the manual form, and confirm both entries and the totals appear in the Time tab for everyone who can open the work item.

**Acceptance Scenarios**:

1. **Given** a work item in a project with time tracking on, **When** a project member starts the timer, **Then** the elapsed time is shown on the work item and in the workspace header (work-item identifier and running clock) and keeps running if they navigate elsewhere or switch device.
2. **Given** a running timer, **When** the person stops it, **Then** a form opens with the measured duration (editable), a description and a Billable toggle defaulting to the project's setting, and saving creates one entry on that work item.
3. **Given** a running timer on work item A, **When** the person starts a timer on work item B, **Then** the timer on A is stopped and saved as an entry and a new timer runs on B.
4. **Given** the Time tab, **When** the person enters `1h 30m`, `1.5` or `90m` and a date, **Then** an entry of 90 minutes is created for that date.
5. **Given** a project with time tracking turned off, **When** anyone tries to log time on one of its work items by any route, **Then** the attempt is refused with a "time tracking disabled" reason and nothing is saved.
6. **Given** a closed or archived work item in a project with time tracking on, **When** a project member logs time, **Then** the entry is accepted.
7. **Given** a member who is not a project admin, **When** they try to log, edit or delete time recorded for another person, **Then** the attempt is refused.
8. **Given** a project admin, **When** they log time on behalf of another member of that project, **Then** the entry is recorded as that person's time, is marked as logged by the admin, and appears in that person's timesheet.
9. **Given** a viewer who is neither a billing manager nor a workspace admin, **When** they open a Time tab, **Then** they see people, dates, durations, descriptions and billable flags, and no monetary value anywhere.
10. **Given** a billing manager or workspace admin, **When** they open a Time tab, **Then** each entry also shows its value (duration × that person's bill rate effective on the entry date).

---

### User Story 2 - Fill in the weekly timesheet (Priority: P1)

A person opens **Time** in the workspace sidebar and lands on **My timesheet** for the current week: columns Monday to Sunday, one row per work item, hours in the cells. They add rows by searching their recent work items or pasting a work-item link, identifier or ID, type hours into cells, and see timer and manual entries in the same grid.

**Why this priority**: One timesheet per person per week across all projects is the core promise; it is what replaces the second tool.

**Independent Test**: As one person with work in two projects, open the current week, add a row by search and one by pasted link, type hours in several cells, reload, and confirm rows and hours persist and match the entries on each work item's Time tab.

**Acceptance Scenarios**:

1. **Given** a person opening Time for the first time in a week, **When** the page loads, **Then** a timesheet for that week exists for them, showing every work item they already logged time on that week.
2. **Given** the Add row search, **When** the person types, **Then** results come only from work items they were assigned, created, commented on or logged time on in the last 30 days and that they can still open.
3. **Given** a pasted work-item link, identifier (`KF-142`) or work-item ID for a work item the person can open in this workspace, **When** they add it, **Then** a row appears showing identifier, title, state, priority and project.
4. **Given** a pasted reference to a work item the person cannot open (another workspace, a project they are not part of, or a work item hidden from them as a guest), **When** they add it, **Then** no row is created and the response is the same "not found" message as for a reference that does not exist, revealing nothing about the work item.
5. **Given** a row with no hours, **When** the person returns later that week, **Then** the row is still there.
6. **Given** a cell, **When** the person types hours, **Then** their timesheet entry for that work item and day is created or updated, and the cell shows the day's total for that work item including timer and manual entries.
7. **Given** a person importing a week from a file, **When** rows reference work items by link or identifier, **Then** each row is resolved and validated under exactly the same rules as adding it by hand, and rows that fail are reported individually without being saved.
8. **Given** a person who has lost access to a project after logging time in it, **When** they open that week, **Then** their own hours remain visible against the work-item identifier, further work-item details are not shown, and they cannot add time there.

---

### User Story 3 - Submit a week and have it approved (Priority: P2)

At the end of the week the person clicks **Submit week**. The timesheet shows who it goes to before they submit. The approver sees the week in **Time → Approvals**, reviews hours by project, and comments, rejects with a reason, or approves. Approved weeks and their entries are locked.

**Why this priority**: Approved weeks are the single source of truth for billing and payouts; without approval nothing may reach an export.

**Independent Test**: Submit a week as one person, approve it as the routed approver, then confirm the entries can no longer be changed by anyone and that a workspace admin can reopen the week.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** the person views it, **Then** the expected approver is shown ("Goes to: …"), determined from the project with the most logged minutes that week.
2. **Given** a draft week, **When** the person submits it (even with zero hours), **Then** it becomes submitted, the approver is recorded, and the approver is notified in-app and by email.
3. **Given** a submitted week, **When** its author corrects an entry, **Then** the change is saved without recalling the week and appears in the week's activity.
4. **Given** a submitted week that its author changed after the approver opened it, **When** the approver clicks Approve, **Then** the approval is not applied, and the approver is shown the updated week to review.
5. **Given** a submitted week, **When** the approver approves it, **Then** the week and every entry in it become approved, who approved and when are recorded, and the author is notified.
6. **Given** an approved week, **When** anyone tries to add, edit, move or delete an entry in it by any route (grid, Time tab, timer, calendar suggestion, import, public API, on-behalf edit), **Then** the attempt is refused.
7. **Given** an approval and an entry edit happening at the same moment, **When** both complete, **Then** either the edit was included in what was approved and reviewed, or the edit was refused; an approved week never contains a change made after approval.
8. **Given** a submitted week, **When** the approver rejects it without a reason, **Then** the rejection is refused; with a reason, the week returns to draft and the author is notified with the reason.
9. **Given** a person whose routed approver would be themselves, **When** they submit, **Then** the week is routed to the workspace default approver or, failing that, to workspace admins, and they are never able to approve their own week in any capacity.
10. **Given** several selected weeks, **When** the approver uses Approve selected, **Then** each week is approved or refused on its own merits and the outcome for each is reported.
11. **Given** an approved week not included in an export marked as sent, **When** a workspace admin reopens it, **Then** it returns to submitted and its entries become editable; if it is in an export marked as sent, reopening is refused.
12. **Given** someone who is neither the week's approver nor a workspace admin, **When** they try to view, approve or reject the week, **Then** the attempt is refused.

---

### User Story 4 - Keep rates private and maintain the rate card (Priority: P2)

A billing manager opens **Settings → Billing rates** and sets each person's default bill rate and cost rate, with optional per-project bill-rate overrides and effective-from dates. Nobody else can see rates or any figure derived from them.

**Why this priority**: "People's rates stay private" is a stated product goal and a precondition for showing any money in reports and exports.

**Independent Test**: Set rates as a billing manager, then, as an ordinary member and as a guest, inspect every screen and data response of the feature and confirm that no rate, value, cost or margin is present.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they toggle the billing-manager flag for a member in Settings → Members, **Then** that member gains or loses billing-manager abilities immediately and the change is recorded.
2. **Given** anyone who is not a workspace admin, **When** they try to set the billing-manager flag on themselves or anyone else by any route, **Then** the attempt is refused.
3. **Given** a billing manager, **When** they add a rate with an effective-from date, **Then** entries dated on or after that date use it and earlier entries keep the previously effective rate.
4. **Given** a per-project bill-rate override, **When** value is calculated for that person's entries in that project, **Then** the override is used instead of their default bill rate.
5. **Given** a person who is neither a billing manager nor a workspace admin, **When** they use any part of the feature, **Then** they never receive a bill rate, cost rate, value, cost or margin, including in data not displayed on screen.

---

### User Story 5 - See where time went (Priority: P3)

A lead opens **Time → Reports**, picks a built-in report or builds a custom one (date range, grouping, filters), saves it and shares its link for the Monday review.

**Why this priority**: Reports turn logged time into decisions, but they depend on entries, approval and rates existing first.

**Independent Test**: With entries across three projects, open the same saved report as a member of one project, as a member of all three, and as a billing manager, and confirm each sees only what their access allows and that people with the same access see identical figures.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they run a report, **Then** it contains only time from projects they are a member of, with Hours, Billable hours and Approved hours.
2. **Given** a billing manager or workspace admin, **When** they run the same report, **Then** it covers all projects and also shows Value, Cost and Margin.
3. **Given** a saved report first opened by a billing manager, **When** an ordinary member opens the same link moments later, **Then** the member sees only their own projects and no monetary columns.
4. **Given** two viewers with the same access, **When** they open the same saved report within ten minutes of each other, **Then** they see identical figures.
5. **Given** a viewer whose access covers only part of a report's scope, **When** they open it, **Then** the report states that it is limited to their projects.
6. **Given** a saved report, **When** someone other than its creator or a workspace admin tries to change or delete it, **Then** the attempt is refused.
7. **Given** a workspace with 2 million time entries, **When** a built-in or saved report is opened, **Then** it appears within 1.5 seconds for 95% of opens.

---

### User Story 6 - Export billing and contractor payouts (Priority: P3)

A billing manager generates a monthly **Billing export** for a client or project, and a **Payout export** per contractor, built only from approved time, and marks them as sent once finance has used them.

**Why this priority**: This is the outcome finance needs, and it is the last link in the chain.

**Independent Test**: With one approved and one submitted week in the same month, run both exports and confirm only the approved week's entries appear and that amounts match hours × the rate effective on each entry's date.

**Acceptance Scenarios**:

1. **Given** approved and unapproved entries in a month, **When** a billing export is run, **Then** only approved billable entries appear, with date, person, work item, description, hours, bill rate and amount, in standard or Xero-ready CSV.
2. **Given** approved hours for contractors with different currencies, **When** a payout export is run, **Then** one file per currency is produced with approved hours × cost rate per contractor.
3. **Given** someone who is neither a billing manager nor a workspace admin, **When** they try to run, list or download an export, **Then** the attempt is refused, including by using a download link received from someone else.
4. **Given** an entry description or work-item title that begins like a spreadsheet formula, **When** the export is opened in a spreadsheet application, **Then** it is displayed as text and is not executed.
5. **Given** an export, **When** a billing manager marks it as sent, **Then** the weeks it contains can no longer be reopened.
6. **Given** an export not yet marked as sent, **When** one of its weeks is reopened, **Then** the export is flagged as out of date.

---

### User Story 7 - Turn calendar meetings into time (Priority: P3)

A person pastes their calendar's ICS address into **My timesheet → Calendar**. Meetings of the current and previous week appear as grey suggestion chips in the day columns; one click turns a suggestion into an entry. The panel shows when the feed was last read and, if it could not be read, why.

**Why this priority**: It raises timesheet completion for meeting-heavy teams but is an optional accelerator on top of the timesheet.

**Independent Test**: Connect a published calendar with a meeting whose title contains a work-item identifier, confirm a pre-filled suggestion appears, convert it, then disconnect and confirm the address and unconverted suggestions are gone while the entry remains.

**Acceptance Scenarios**:

1. **Given** a valid public calendar address, **When** the person connects it, **Then** events of the current and previous week appear as suggestions, excluding all-day events and events marked free.
2. **Given** an event whose title or description contains the identifier of a work item the person can open, **When** suggestions are generated, **Then** the suggestion is pre-filled with that work item; an identifier for a work item they cannot open is ignored.
3. **Given** a connected feed, **When** the person views the panel, **Then** they see the calendar's host name only, never the full address, plus the last sync time and a Sync now button usable at most once a minute.
4. **Given** a feed that cannot be read, **When** the person views the panel, **Then** they see the response status and up to the first 2 KB of what the calendar server returned, displayed as inert plain text.
5. **Given** a calendar address that points, directly or through any redirect, at an internal, loopback, link-local or otherwise non-public destination that is not an approved calendar server, **When** it is connected or synced, **Then** nothing is fetched from that destination, the panel reports that the address is not allowed, and no detail about the destination is revealed.
6. **Given** a self-managed instance whose instance admin permits calendar servers on the organization's network, **When** a workspace admin lists their Exchange server and a person connects a feed on it, **Then** the feed is read.
7. **Given** ten consecutive failed reads, **When** the tenth fails, **Then** the feed is paused and the person is notified.
8. **Given** a connected feed, **When** the person disconnects it, **Then** the stored address and all unconverted suggestions are removed and converted entries remain.

---

### User Story 8 - Configure time tracking (Priority: P3)

An instance admin turns the Time tracking feature on or off for the instance. A workspace admin sets the default approver, rounding, whether calendar suggestions are available and the workspace's own-network calendar servers. A project admin turns time tracking on for a project and sets its client name and whether time is billable by default.

**Why this priority**: Sensible defaults make the feature usable without configuration; settings refine it.

**Independent Test**: Change each setting and confirm the corresponding behaviour changes (routing fallback, rounding of new entries, calendar panel availability, default of the Billable toggle).

**Acceptance Scenarios**:

1. **Given** the instance flag is off, **When** anyone uses the product, **Then** no time-tracking screens appear and all time-tracking operations are refused.
2. **Given** a rounding setting of 15 minutes, **When** a 22-minute timer is saved, **Then** the entry is 15 minutes; a 23-minute timer becomes 30.
3. **Given** calendar suggestions turned off for the workspace, **When** members open their timesheet, **Then** the Calendar panel is unavailable and no feeds are read.
4. **Given** a project with Billable by default turned off, **When** a new entry form opens, **Then** the Billable toggle starts off.
5. **Given** someone who is not a workspace admin, **When** they try to change workspace time-tracking settings, **Then** the attempt is refused.

---

### Edge Cases

- **Timer left running**: a timer stopped after more than 24 hours offers at most 24 hours; the entry is dated on the day the timer started in the person's timezone.
- **Timer and lost eligibility**: if time tracking is turned off, the person loses access, or the target week is approved while a timer runs, stopping it saves nothing and tells the person the elapsed time so they can log it elsewhere.
- **Daily total**: a person's entries for one day cannot total more than 24 hours across all work items; the change that would exceed it is refused.
- **Cell lower than existing entries**: typing a cell total lower than the sum of that day's timer/manual entries for the work item is refused with a pointer to those entries; clearing a cell removes only the timesheet entry.
- **Moving an entry** to another date or work item requires that both the source and target weeks are unapproved and that the person may log time on the target work item.
- **Time tracking turned off on a project with existing time**: existing entries stay in timesheets, approvals, reports and exports and can still be corrected or deleted by those entitled; new time is refused.
- **Deleting a work item or project with approved time** is refused with a message pointing to the time; unapproved time is deleted with the work item.
- **Approver no longer eligible** (removed from the workspace or project, deactivated, or the same person as the author): the week falls back to the default approver, then to workspace admins.
- **Tie for the main project**: the project of the most recent entry wins. A week with zero hours goes to the default approver, then to workspace admins.
- **Approver not a member of every project in the week**: hours from projects the approver cannot open are shown as a single "other projects" total without project or work-item details.
- **Entry with no applicable rate**: value and cost are shown as "no rate" and excluded from totals; exports list such entries as warnings before the file is generated.
- **Mixed currencies**: monetary totals are shown per currency; nothing is converted.
- **Calendar**: recurring events produce one suggestion per occurrence; re-syncing never duplicates a suggestion or alters an entry already converted; events marked private are suggested without copying their title into the entry; oversized or slow feeds are abandoned with a clear status.
- **Published projects**: time entries, totals and people's hours never appear on publicly published project pages.
- **Rate changed after an export**: files already generated are unchanged; rate-card changes are recorded with who and when.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: A time entry MUST record a work item, the person whose time it is, a date, a duration of 1–1,440 minutes, an optional description of at most 2,000 characters, a billable flag, and a source (timer, manual, timesheet, calendar, API).
- **FR-002**: The source, the person who actually created the entry, the entry's week and its approval state MUST be set by the system and MUST NOT be settable or alterable by the caller through any route.
- **FR-003**: Each person MUST have at most one running timer per workspace; starting another stops and saves the running one. The timer MUST be held by the system so it survives reloads and continues across devices.
- **FR-004**: Time MUST be loggable only on work items in projects with time tracking turned on, including closed and archived work items; otherwise the attempt is refused with a machine-readable "time tracking disabled" reason.
- **FR-005**: A person MUST be able to log time only on work items they can currently open, and only as themselves, unless FR-006 applies. For guests this follows the project's existing guest-visibility rules.
- **FR-006**: An admin of a project MUST be able to log, edit and delete time for people who are members of that project, on work items of that project only. Such entries MUST show who logged them and be visible to the person concerned in their timesheet.
- **FR-007**: A person MUST be able to edit and delete their own entries until the week containing them is approved.
- **FR-008**: The total of one person's entries for one day MUST NOT exceed 24 hours.
- **FR-009**: Durations MUST be accepted as hours-and-minutes (`1h 30m`), decimal hours (`1.5`) or minutes (`90m`) and rounded to the workspace's rounding increment.
- **FR-010**: The work item's Time tab MUST show totals (logged; estimate and remaining when the project uses time estimates) and entries newest first with person, date, duration, description and billable flag, to everyone who can open the work item while signed in. It MUST NOT be exposed on publicly published pages.
- **FR-011**: The public API MUST offer time entries under the same rules as the application; a token acts only as the person it belongs to and gains no ability that person lacks.

**Timesheets**

- **FR-012**: There MUST be exactly one timesheet per person per workspace per ISO week (Monday start, by the person's timezone), created on the first entry in the week or the first time the week is opened.
- **FR-013**: The grid MUST list every work item the person logged time on that week plus rows they added; added rows persist for the week with no hours.
- **FR-014**: Adding a row MUST accept a work-item link, an identifier or a work-item ID, resolve it within the current workspace only, and succeed only if the person can currently open that work item and its project has time tracking on.
- **FR-015**: A reference that does not resolve and a reference the person may not open MUST produce the same response, with no work-item or project information in either.
- **FR-016**: Row details (identifier, title, state, priority, project) MUST reflect the person's access at the time they are shown, not only at the time the row was added.
- **FR-017**: Reference resolution and all entry rules MUST behave identically from the grid, the public API and the week import.
- **FR-018**: A person MUST be able to view and edit only their own timesheet; approvers and workspace admins see others' weeks only through Approvals.
- **FR-019**: Submitting MUST be allowed with zero hours.

**Approval**

- **FR-020**: The approver MUST be derived at submission: the lead of the project with the most minutes that week (tie: project of the most recent entry); if there is no eligible lead, the workspace default approver; if none, all workspace admins. It MUST be shown before submission, stored on the week, and re-derived on resubmission after a rejection.
- **FR-021**: Nobody MUST be able to approve their own week, whether as project lead, default approver or workspace admin. A candidate approver who is the author, or who is no longer an active member, is skipped in FR-020.
- **FR-022**: Approve and Reject MUST be available only to the week's approver and to workspace admins, and only on submitted weeks. Eligibility MUST be checked at the moment of the action.
- **FR-023**: Submitted weeks MUST remain editable by their author without recall; every change after submission MUST appear in the week's activity.
- **FR-024**: An approval MUST apply only to the content the approver was shown. If the week changed since then, the approval is refused and the current content presented.
- **FR-025**: Approving MUST mark the week and all of its entries approved and record who and when, as one indivisible change. No entry may be created in, changed in, moved into or out of, or deleted from an approved week by any route, including when that write is in flight at the moment of approval.
- **FR-026**: Rejecting MUST require a reason, return the week to draft and notify the author.
- **FR-027**: Approve selected MUST apply FR-021 to FR-025 to each week separately and report each outcome.
- **FR-028**: Only workspace admins MUST be able to reopen an approved week (back to submitted), and only when it is not in an export marked as sent.
- **FR-029**: Approval cards MUST show the person, total and billable hours, and entries grouped by project, limited to projects the approver can open; the remainder is shown as an undetailed total.
- **FR-030**: Comments, the rejection reason and the week's activity MUST be visible only to the week's author, its approver and workspace admins.
- **FR-031**: Work items and projects holding approved time MUST NOT be deletable; the refusal points to the time.
- **FR-032**: Submit, approve, reject and reopen MUST notify the affected people in-app and by email. Notifications MUST NOT contain rates or monetary amounts.

**Rates and confidentiality**

- **FR-033**: The rate card MUST hold, per person, a default bill rate and cost rate with currency and effective-from date, and optional per-project bill-rate overrides; an entry uses the rate effective on its date.
- **FR-034**: Only billing managers and workspace admins MUST be able to see or change the rate card. Changes MUST be recorded with who and when.
- **FR-035**: Bill rates, cost rates, and every figure derived from them (value, cost, margin, export amounts) MUST be delivered only to billing managers and workspace admins. For everyone else they MUST be absent from the data itself, not merely hidden on screen. This applies to the Time tab, timesheet, approvals, reports, activity, notifications and the public API.
- **FR-036**: The billing-manager flag MUST be granted and revoked only by workspace admins; the change takes effect immediately and is recorded.

**Reports**

- **FR-037**: Three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports MUST be available, with a date range, grouping by project, person, client, week or label, and filters for project, person, billable and approval status.
- **FR-038**: Report content MUST be limited to projects the viewer is a member of; billing managers and workspace admins see all projects. The limit MUST be applied for every viewer on every open, regardless of who opened or saved the report before and regardless of any stored result.
- **FR-039**: Hours, Billable hours and Approved hours MUST be available to all permitted viewers. Value, Cost and Margin, and the Profitability report, MUST be available only to billing managers and workspace admins.
- **FR-040**: Viewers with identical access opening the same report within ten minutes MUST see identical figures; figures may be up to ten minutes old. A report limited by the viewer's access MUST say so.
- **FR-041**: Saved reports MUST be listed for all non-guest workspace members. Only the creator and workspace admins may rename, change or delete one. A report link works only for signed-in people entitled to reports.
- **FR-042**: Filter choices and saved definitions MUST NOT reveal names of projects or people outside the viewer's access.
- **FR-043**: Built-in and saved reports MUST open within 1.5 seconds for 95% of opens in workspaces with up to 2 million entries.

**Exports**

- **FR-044**: Only billing managers and workspace admins MUST be able to run, list, download and mark exports as sent. Entitlement MUST be checked at download time; possession of a link alone MUST NOT give access to a file.
- **FR-045**: The billing export MUST contain approved billable entries for one client or project and one month (date, person, work item, description, hours, bill rate, amount) as standard or Xero-ready CSV. The payout export MUST contain approved hours per contractor for a month multiplied by cost rate, one file per currency.
- **FR-046**: Exports MUST be built from current data at the time they are run and MUST include approved entries only.
- **FR-047**: User-entered text in export files MUST be written so that spreadsheet applications treat it as text, never as a formula.
- **FR-048**: Each export MUST be recorded with who ran it, when, its kind, period and scope. Marking as sent is permanent in v1. An unsent export whose weeks were reopened MUST be flagged as out of date.

**Calendar suggestions**

- **FR-049**: Each person MUST be able to connect one calendar feed per workspace. The address is a secret: it MUST be stored protected, shown back only as its host name, and MUST NOT appear in status text, error excerpts, notifications, activity or logs.
- **FR-050**: Feeds MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now at most once per minute per person. Reads MUST be bounded in time (20 seconds), size (5 MB) and redirects (5).
- **FR-051**: The system MUST fetch a feed only from public internet destinations over standard web addresses. The check MUST apply to the destination actually contacted, at the first request and at every redirect. Loopback, link-local and infrastructure-metadata destinations MUST never be contacted.
- **FR-052**: Calendar servers on an organization's own network MUST be reachable only when both hold: the instance admin has permitted own-network calendar servers and the address ranges they may fall in, and a workspace admin has listed that server for the workspace. By default, and on Cloud, nothing is permitted. A redirect leaving the listed servers is checked under FR-051.
- **FR-053**: A refused destination MUST be reported to the person only as "address not allowed", with no information about what it resolved to or whether anything answered.
- **FR-054**: Suggestions MUST be generated for events of the current and previous week, excluding all-day and "free" events, uniquely per event occurrence. They are visible only to the feed's owner.
- **FR-055**: A suggestion MUST be pre-filled only with a work item the person can open in a project with time tracking on. Converting a suggestion creates an entry under all the rules for manual entries.
- **FR-056**: The panel MUST show the last sync time and, after a failed read, the status and at most the first 2 KB of the response, to the feed's owner only and as inert plain text.
- **FR-057**: After 10 consecutive failures a feed MUST be paused and its owner notified; Sync now or a new address resumes it. Disconnecting MUST delete the address and all unconverted suggestions.

**Settings and administration**

- **FR-058**: An instance-level Time tracking switch MUST gate the whole feature (on by default from self-managed 1.14).
- **FR-059**: Workspace admins MUST be able to set the default approver (an active, non-guest member), rounding (1, 5, 6 or 15 minutes), calendar suggestions on/off (default on) and, within FR-052, the workspace's own-network calendar servers.
- **FR-060**: Project admins MUST be able to turn time tracking on or off for their project and set its client name and Billable by default (default on).
- **FR-061**: All time-tracking data MUST be isolated per workspace: an identifier belonging to another workspace is treated as non-existent in every operation.

**Activity and measurement**

- **FR-062**: Creating, changing and deleting an entry MUST appear in the work item's activity; submit, approve, reject, reopen and post-submission edits MUST appear in the week's activity. Activity never contains monetary figures.
- **FR-063**: The product MUST make measurable: adoption (projects with weekly entries, entries per active person, share by source), approval health (submit-to-approve time, reject rate, reopens), calendar (feeds connected, suggestions shown vs converted, failure rate by status) and report speed.

### Key Entities *(include if feature involves data)*

- **Time entry**: a person's time on one work item on one date; minutes, description, billable flag, source, who logged it, the week it belongs to and whether that week is approved.
- **Timesheet (week)**: one per person, workspace and week; status draft / submitted / approved; approver, who approved and when, rejection reason; has rows, entries, comments and activity.
- **Timesheet row**: a work item pinned to a week so it shows with no hours.
- **Running timer**: the person's single active timer in a workspace, with its work item and start time.
- **Calendar feed**: a person's connected calendar in a workspace; protected address, host, last sync, last status and excerpt, failure count, paused state.
- **Calendar suggestion**: an event occurrence from a feed; times, title, optional matched work item, and the entry it was converted into.
- **Rate**: a person's bill and cost rate with currency and effective-from date, optionally specific to a project.
- **Billing-manager designation**: a per-member marker in a workspace, set by workspace admins.
- **Project time settings**: time tracking on/off (existing), client name, billable by default.
- **Workspace time settings**: default approver, rounding, calendar suggestions on/off, own-network calendar servers.
- **Saved report**: a named definition (date range, grouping, filters) with its creator.
- **Export**: a billing or payout file for a period and scope; who ran it, when, and when it was marked sent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log time in under 10 seconds from a work item, a timesheet cell or a calendar suggestion.
- **SC-002**: Each person has exactly one timesheet per week that shows all their time across all projects, with no duplicates.
- **SC-003**: 100% of entries in billing and payout exports belong to weeks approved by someone other than the person whose time it is.
- **SC-004**: 0 changes are ever present in an approved week that were made after its approval or were not part of what the approver reviewed, including under simultaneous use.
- **SC-005**: In an audit covering every screen and data response of the feature, people who are neither billing managers nor workspace admins receive 0 rates, values, costs or margins.
- **SC-006**: In the same audit, no person receives a title, state, project name or hours for a work item or project they cannot open, through row adding, calendar matching, approvals or reports.
- **SC-007**: Built-in and saved reports open within 1.5 seconds for 95% of opens with 2 million entries, including when 60 people open the same report within a few minutes, and viewers with the same access see identical figures.
- **SC-008**: Calendar feeds never cause the system to contact a destination that is neither public nor an approved calendar server; a test set of internal, loopback, metadata and redirecting addresses yields 0 contacts and 0 disclosed details.
- **SC-009**: A person whose feed fails can tell from the panel alone whether the link expired or returned a sign-in page, with no support ticket.
- **SC-010**: Median time from submit to approve is under 24 hours; an approver can clear 15 submitted weeks in under 5 minutes.
- **SC-011**: The feature behaves the same on Cloud and self-managed, except that own-network calendar servers are available only where the instance admin permits them.
- **SC-012**: Within one quarter of general availability, at least 50% of projects with time tracking on have one or more entries per week.

## Assumptions

### Decisions that differ from the PRD

The PRD's stated goals take precedence over its detailed design where the two conflict. Each item below is a deliberate departure and should be confirmed with the PRD author (Ingrid Solberg) and engineering lead (Rahul Menon) before planning is finalized.

- **Value is not shown to everyone on the Time tab** (PRD §5.1, §7.2). Value is duration × a person's bill rate, so showing it reveals the rate, which contradicts goal 4. Value is shown only to billing managers and workspace admins. Project leads who need to see client cost, as Kestrel's asked, can be made billing managers.
- **Value in reports is restricted like Cost and Margin** (PRD §5.5, FR-21), for the same reason; the Profitability report follows.
- **Shared report results never cross access levels** (PRD §7.5). The PRD stores one result per report for all viewers although content depends on the viewer; a member opening a report after a billing manager would receive all projects and cost figures. "Everyone sees the same numbers" is therefore defined as: everyone with the same access sees the same numbers, and limited views say they are limited.
- **Pasted work-item references are resolved only to work items the person can open, in the current workspace** (PRD §5.2, FR-8). "Paste any work-item link" would otherwise return the title, state, priority and project of any work item whose identifier or ID is known or guessed. The same applies to identifiers found in calendar events and to the recent-items search.
- **Nobody approves their own week** (PRD §7.4). Routing to the lead of the person's main project means a contractor who leads a project approves their own hours and therefore their own payout; since any member can create a project and lead it, anyone could arrange this. Self-approval is excluded for every role, with fallback to the default approver and then workspace admins. A workspace with a single admin and no other eligible approver cannot approve that admin's own weeks until a second approver exists.
- **Approval covers what the approver saw, and locking is indivisible** (PRD §7.4). Because submitted weeks stay editable and the approvals queue is loaded once, the PRD's "check, then save" would let hours change between review and approval, or slip in during it. The no-recall editing Halcyon asked for is kept in full.
- **Own-network calendar servers require the instance admin's permission, and redirects are checked at every step** (PRD §7.3, §10). As written, any workspace admin (anyone can create a workspace) could list internal addresses and have the system fetch them and show back 2 KB of the response; redirects were also followed unchecked. On Cloud the setting is unavailable; customer servers that are not reachable from the internet cannot be read from Cloud in any case. Norrland's self-managed Exchange case is fully supported. Kestrel's Nextcloud works on Cloud only if published at a public address.
- **Export files require sign-in and current entitlement to download** (PRD §7.1 reuses a pattern that emails a direct download link). Payout and billing files contain rates; the email notifies and leads to the Exports page.
- **Approvers see detail only for projects they can open** (PRD §5.4); other hours appear as a total.
- **Project admins act on behalf of others only inside their own project and visibly** (PRD FR-4, §7.2); an entry can be edited by a project admin only if they administer the project that entry belongs to.
- **Reports are not available to guests** (PRD §9 says "any workspace member"). Guests are typically client staff; utilization of the host's people is not theirs to see. Guests still log time and submit weeks.

### PRD open questions, resolved

- The timer is held by the system and survives across browsers and devices; whichever device stops it, stops it.
- No "non-billable reason" picklist in v1.
- Payout export produces one file per currency; reports total money per currency without conversion.
- Week start is Monday only in v1.
- Logged time is not shown on cycle or module progress charts in v1.

### Other assumptions

- "One running timer per person" is per workspace, so a timer never shows one workspace's work item inside another.
- Rounding is to the nearest increment, with a minimum of one increment.
- A grid cell shows the day's total for the work item; typing adjusts the person's single timesheet-source entry to reach that total.
- A 24-hour daily cap per person is added to protect payouts from accidental or inflated totals.
- Unapproved time is deleted with its work item; approved time blocks deletion of the work item and of its project (PRD FR-18 names work items only).
- The billing-manager designation may be given to a member of any role, including a guest, because it is an explicit workspace-admin decision.
- The default approver must be a non-guest member.
- The week import accepts a CSV file for one's own week only.
- Converting a calendar suggestion copies the event title into the entry description, except for events marked private.
- The 2 KB failure excerpt is kept as the PRD describes because FR-051 to FR-053 limit it to public or approved servers.
- Residual risk accepted for v1: two people can still collude (one leads a project, the other logs most time there). Mitigations are the visible approver, the week's activity and workspace admins' view of all submitted weeks.
- The product's existing link-preview fetching already checks destinations at every redirect and connects only to the address it checked; calendar reading is expected to rely on the same protection rather than a weaker one.
- Existing roles, project membership, guest-visibility rules, project leads, notifications, email delivery and the existing project time-tracking toggle are reused unchanged.
- Out of scope: invoicing, payments, tax, employee payroll, automatic capture from IDE or browser activity, changes to estimates, and writing to calendars.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no project principles were applied.
