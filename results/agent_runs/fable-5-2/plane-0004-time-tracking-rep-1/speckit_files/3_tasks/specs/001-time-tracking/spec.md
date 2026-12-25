# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (doc rev 5, 2026-12-04, Jira epic WM-1820). Put the feature behind Plane's existing per-project time-tracking switch: worklogs and a timer on work items, a weekly timesheet across projects, calendar suggestions, submit & approve, a rate card, reports, and billing and contractor-payout exports built from approved time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest of a project that has time tracking turned on opens a work item and records time against it, either by running a timer or by typing a duration and a date. The work item's **Time** tab (which replaces today's empty "Worklog" state) shows the total logged, the estimate and what remains, and the list of entries.

**Why this priority**: Every other part of the feature (timesheets, approval, reports, exports) is built from time entries. On its own this already replaces the second tool for teams that just want to know where the time went.

**Independent Test**: Turn time tracking on for a project, log time on a work item with the timer and manually, and confirm the entries and totals appear on the Time tab for the people who can open the work item.

**Acceptance Scenarios**:

1. **Given** a work item in a project with time tracking on, **When** a project member starts the timer, **Then** the timer is shown running on the work item and in the workspace header with the work item's identifier and elapsed time.
2. **Given** a running timer, **When** the person stops it, **Then** a form opens with the measured duration (editable), a description and a Billable toggle defaulting to the project's setting, and saving it creates one entry for that person.
3. **Given** a running timer on one work item, **When** the person starts a timer on another work item, **Then** the first timer is stopped and saved as an entry and the new timer starts.
4. **Given** the Time tab, **When** the person chooses Log time and enters `1h 30m`, `1.5` or `90m` and a date, **Then** a 90-minute entry is created for that date.
5. **Given** a project with time tracking off, **When** anyone tries to log time on one of its work items by any route, **Then** the attempt is refused with a "time tracking disabled" reason.
6. **Given** an archived or closed work item in a project with time tracking on, **When** a project member logs time on it, **Then** the entry is accepted.
7. **Given** a work item with entries from several people, **When** someone who can open the work item views the Time tab, **Then** they see the totals bar (logged, estimate if the project uses time estimates, remaining) and the entries newest first with person, date, duration, description and billable flag.
8. **Given** the same Time tab, **When** the viewer is not a billing manager or workspace admin, **Then** no monetary value or rate is shown or delivered to them; **When** the viewer is a billing manager or workspace admin, **Then** each entry also shows its value.
9. **Given** a member or guest who is not a project admin, **When** they try to log, edit or delete time in another person's name, **Then** it is refused.
10. **Given** a project admin, **When** they log or correct time for another member of that project on a work item of that project, **Then** it is accepted and the activity shows who made the change and whose time it is.
11. **Given** a person who cannot open a work item (not in the project, or a guest limited to their own work items), **When** they try to read or log time on it, **Then** it is refused exactly as if the work item did not exist.

---

### User Story 2 - Fill in the weekly timesheet (Priority: P1)

A person opens **Time** in the workspace sidebar and sees **My timesheet** for the current week: days Monday to Sunday as columns, work items from all their projects as rows, hours in the cells. They add rows by searching their recent work items or by pasting a work-item link, identifier or ID, type hours into cells, and see their timer and manual entries in the same grid.

**Why this priority**: One timesheet per person per week across projects is the second core goal, and it is the unit that is later submitted, approved and exported.

**Independent Test**: With entries from Story 1 in two projects, open My timesheet, add a row by pasting a link, type hours in cells, reload, and confirm the week shows all entries and rows.

**Acceptance Scenarios**:

1. **Given** a person with entries on three work items this week, **When** they open My timesheet, **Then** the current week is shown with one row per work item and the hours they logged each day, whatever the entry's origin.
2. **Given** the Add row search, **When** the person types, **Then** matches come from work items they were assigned, created, commented on or logged time on in the last 30 days and can still open.
3. **Given** a pasted work-item link, identifier (`KF-142`) or work-item ID, **When** the person can open that work item and its project has time tracking on, **Then** a row is added showing identifier, title, state, priority and project.
4. **Given** a pasted reference to a work item the person cannot open (another workspace, a project they are not in, or a work item hidden from them as a guest), **When** they add the row, **Then** it is refused with the same "not found" answer given for a reference that does not exist, and no detail of the work item (title, state, priority, project) is returned.
5. **Given** a row with no hours, **When** the person returns later in the week, **Then** the row is still there.
6. **Given** an empty cell, **When** the person types hours, **Then** a single timesheet entry for that work item and day is created; typing again changes that same entry.
7. **Given** a cell that already contains timer or manual entries, **When** the person types a new total, **Then** the cell's timesheet entry is adjusted so the day's total equals what was typed; a total lower than the timer and manual entries already in the cell is refused with a pointer to those entries.
8. **Given** a week file exported from another tool, **When** the person imports it into their week, **Then** each line is resolved and checked exactly as if it had been typed into the grid, and lines that fail are reported individually without being imported.
9. **Given** a person who has since lost access to a work item on their timesheet, **When** they open the week, **Then** their own hours remain but the work item's current details are no longer shown and no new time can be added to it.

---

### User Story 3 - Submit and approve a week (Priority: P1)

At the end of the week a person submits their timesheet. It is routed to one approver: the lead of the project where they logged most of their time, otherwise the workspace's default approver, otherwise the workspace admins. The author can keep correcting the week until it is approved. The approver reviews the week in **Time → Approvals** and approves or rejects it. Approved weeks are locked.

**Why this priority**: Approved weeks are the single source of truth for billing and payouts; without approval, nothing may reach an export.

**Independent Test**: Submit a week, confirm the right approver is notified and sees it, correct an entry after submission, approve it, and confirm the week and its entries can no longer be changed.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** the person views it, **Then** the timesheet shows who it will go to ("Goes to: Ana Ruiz").
2. **Given** a draft week, **When** the person submits it, **Then** it becomes submitted and the approver is notified in the app and by email; a week with zero hours can be submitted.
3. **Given** a week whose main project is led by the submitter themselves, **When** it is submitted, **Then** it is routed past them to the default approver, or to the workspace admins if there is no default approver or the default approver is also the submitter.
4. **Given** a submitted week, **When** its author edits, adds or deletes entries, **Then** the changes are accepted, appear in the week's activity, and the approver's card shows that the week changed after submission.
5. **Given** a submitted week whose edits move most of its minutes to a different project, **When** the edit is saved, **Then** the week is re-routed to the approver for the new main project and both the previous and the new approver are informed.
6. **Given** an approver looking at a week, **When** the author changes the week before the approver clicks Approve, **Then** the approval is not applied; the approver is shown the updated week and must approve again.
7. **Given** a submitted week, **When** its approver or a workspace admin other than its author approves it, **Then** the week and every entry in it become approved, with who approved and when recorded, and the author is notified.
8. **Given** a submitted week, **When** anyone tries to approve or reject their own week (as approver, workspace admin or otherwise), **Then** it is refused.
9. **Given** a submitted week, **When** the approver rejects it, **Then** a reason is required, the week returns to draft and the author is notified with the reason; on resubmission the approver is worked out again.
10. **Given** several selected weeks, **When** the approver chooses Approve selected, **Then** each week is approved or refused individually by the same rules and the result per week is shown.
11. **Given** an approved week, **When** anyone (author, project admin, any automated route) tries to add, change, move in or out, or delete an entry of that week, **Then** it is refused.
12. **Given** an approved week not included in an export marked as sent, **When** a workspace admin reopens it, **Then** it returns to submitted and its entries are editable again; anyone else, or any week in a sent export, is refused.
13. **Given** a work item or project with approved time, **When** someone tries to delete it, **Then** the deletion is refused with a message pointing to the approved time.
14. **Given** an approver reviewing a week that contains time in a project the approver is not a member of, **When** they open the card, **Then** that project's time appears as project name and hours only, without work-item titles or entry descriptions.

---

### User Story 4 - Rate card and private rates (Priority: P2)

A billing manager or workspace admin maintains the workspace rate card: a default bill rate and cost rate per person, optional per-project bill-rate overrides, each with an effective-from date. Workspace admins grant the billing-manager permission per member. Everyone else works in hours and never sees a rate or anything a rate can be derived from.

**Why this priority**: Rates turn hours into money for reports and exports, and their privacy is an explicit product goal. It is not needed to log or approve time.

**Independent Test**: Grant billing manager to a member, enter rates with two effective dates and a project override, and confirm entries are valued with the correct rate while a regular member, a project lead and a guest see no rate or monetary value anywhere.

**Acceptance Scenarios**:

1. **Given** a workspace admin in Settings → Members, **When** they toggle Billing manager for a member, **Then** that member gains or loses rate-card, cost/margin and export abilities, and the change is recorded.
2. **Given** anyone who is not a workspace admin, **When** they try to give themselves or someone else the billing-manager permission by any route, **Then** it is refused.
3. **Given** a rate card with a rate effective 1 January and another effective 1 March, **When** entries dated February and March are valued, **Then** each uses the rate in effect on its own date.
4. **Given** a per-project bill-rate override, **When** an entry in that project is valued, **Then** the override is used instead of the person's default bill rate.
5. **Given** a person who is neither billing manager nor workspace admin, **When** they open any time-tracking screen or request any time-tracking data, **Then** no bill rate, cost rate, value, cost or margin is present in what they receive.
6. **Given** a member who has just lost the billing-manager permission, **When** they next open the rate card, a report or an export file, **Then** they are treated as a regular member immediately.

---

### User Story 5 - Reports (Priority: P2)

Leads and finance open **Time → Reports** to answer "where did our time go" and "are we making money on this client". There are three built-in reports and custom reports with a date range, a grouping and filters. Reports can be saved, appear in the sidebar and can be shared by link.

**Why this priority**: Reports are the main reason leads and finance open the feature, but they depend on entries, approval and rates.

**Independent Test**: With entries in three projects, open the same saved report as a member of one project, as a billing manager and as a guest, and confirm each sees only what they are entitled to, quickly, and that two people with the same access see identical figures.

**Acceptance Scenarios**:

1. **Given** Time → Reports, **When** a member opens it, **Then** Utilization by person, Hours by project and Profitability by project are offered, plus custom reports with date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status).
2. **Given** a member who belongs to two of five projects, **When** they run any report, **Then** only those two projects' time is included; workspace admins and billing managers see all projects.
3. **Given** a regular member, **When** they run a report, **Then** the columns are Hours, Billable hours and Approved hours; billing managers and workspace admins additionally see Value, Cost and Margin.
4. **Given** a saved report that a billing manager opened a moment ago, **When** a regular member opens the same report or its shared link, **Then** the member receives only their own projects and no monetary columns, regardless of what was prepared for the earlier viewer.
5. **Given** sixty leads with the same access opening the same saved report within a few minutes, **When** each opens it, **Then** each sees identical figures and the report opens within the performance target.
6. **Given** a saved report, **When** someone other than its creator or a workspace admin tries to rename, change or delete it, **Then** it is refused.
7. **Given** a guest, **When** they open Reports, **Then** they see reports over their own time only.
8. **Given** a report shown to a viewer, **When** the figures are up to ten minutes old, **Then** the report states when it was computed.

---

### User Story 6 - Billing and payout exports (Priority: P2)

A billing manager or workspace admin produces a monthly **Billing export** for a client or project and a monthly **Payout export** for contractors, both built only from approved time, and marks an export as sent once it has gone to the client or to finance.

**Why this priority**: This is what removes month-end reconciliation and lets agencies bill and pay from Plane; it depends on approval and rates.

**Independent Test**: Approve some weeks and leave others submitted, run both exports for the month, and confirm only approved time appears, amounts match the rate card, and only billing managers and admins can run or download them.

**Acceptance Scenarios**:

1. **Given** approved and unapproved entries in a month, **When** a billing export is run for a client or project, **Then** it contains only approved billable entries with date, person, work item, description, hours, bill rate and amount, in the standard or the Xero-ready layout.
2. **Given** approved hours for several contractors, **When** a payout export is run for a month, **Then** it lists each selected contractor's approved hours, cost rate and amount, one file per currency.
3. **Given** a finished export, **When** the person who ran it is told it is ready, **Then** they receive a time-limited way to download it, and the file can be downloaded only by someone who is a billing manager or workspace admin at the moment of download.
4. **Given** an entry whose description or work-item title begins with characters a spreadsheet would treat as a formula, **When** it is exported, **Then** the cell opens as plain text in a spreadsheet application.
5. **Given** an export, **When** it is marked as sent, **Then** who and when is recorded and the weeks it covers can no longer be reopened.
6. **Given** approved entries with no applicable rate, **When** an export is run, **Then** the export completes and lists those entries as unpriced rather than silently valuing them at zero.
7. **Given** a regular member or project lead, **When** they try to run, list or download exports, **Then** it is refused.

---

### User Story 7 - Calendar suggestions (Priority: P3)

A person connects their calendar's private feed address in **My timesheet → Calendar**. Meetings of the current and previous week appear as grey suggestion chips in the timesheet; one click turns a suggestion into a time entry. The panel shows when the calendar was last read and, when it cannot be read, enough information for the person to tell why.

**Why this priority**: It raises timesheet completion for meeting-heavy teams, but the feature is complete without it.

**Independent Test**: Connect a public calendar feed with a few events, confirm suggestions appear and convert to entries; connect an unreadable address and confirm the panel explains the failure; confirm addresses pointing at internal systems are refused.

**Acceptance Scenarios**:

1. **Given** a valid feed address, **When** the person saves it, **Then** it is stored protected, only its host is ever shown back, and suggestions appear for timed, non-"free" events of the current and previous week.
2. **Given** an event whose title or description contains the identifier of a work item the person can open in a project with time tracking on, **When** the suggestion is shown, **Then** it is pre-filled with that work item; otherwise the person picks one, and nothing about work items they cannot open is revealed.
3. **Given** a suggestion, **When** the person clicks it and the week is not approved, **Then** a calendar entry is created for that day with the event's duration, and the suggestion is not offered again.
4. **Given** a connected feed, **When** the person has opened their timesheet within the last 7 days, **Then** the feed is re-read about every 15 minutes; Sync now re-reads it immediately, at most once a minute.
5. **Given** a feed that cannot be read, **When** the person opens the panel, **Then** it shows the last sync time, the response status and, for publicly reachable servers, the first 2 KB of what the server returned, displayed as inert plain text.
6. **Given** a feed address (or any redirect it leads to) that points at a loopback, link-local, private or otherwise internal address, **When** it is saved or read, **Then** it is refused with a generic reason and nothing from that address is fetched or shown, unless the destination is a calendar server the instance has been allowed to reach (see FR-052).
7. **Given** ten consecutive failed reads, **When** the tenth fails, **Then** the feed is paused and the person is notified; saving the address again or Sync now resumes it.
8. **Given** a connected feed, **When** the person disconnects it, **Then** the address and all unconverted suggestions are removed; entries already created stay.
9. **Given** calendar suggestions turned off for the workspace, **When** anyone opens their timesheet, **Then** no feed is read and no suggestion is shown.

---

### User Story 8 - Workspace and project settings (Priority: P3)

Workspace admins configure time tracking for the workspace (default approver, rounding, calendar suggestions, billing managers); project admins set the client name and whether time is billable by default alongside the existing Time tracking toggle; instance administrators can turn the whole feature on or off.

**Why this priority**: Sensible defaults let the feature work without configuration; settings refine it.

**Independent Test**: Change each setting and confirm the described behaviour changes, and that only the stated role can change it.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they pick a default approver, **Then** only active, non-guest workspace members can be chosen and weeks whose main project has no eligible lead go to that person.
2. **Given** rounding set to 15 minutes, **When** a 22-minute timer is saved, **Then** the entry is 15 minutes; with rounding at 1 minute it stays 22.
3. **Given** a project admin, **When** they set Client name and Billable by default, **Then** new entries in the project default to that billable setting and reports can group by that client.
4. **Given** the instance-wide feature switch is off, **When** anyone uses any time-tracking screen or route, **Then** the feature is unavailable, and existing data is kept untouched.
5. **Given** anyone who is not a workspace admin, **When** they try to change workspace time-tracking settings, **Then** it is refused.

---

### Edge Cases

- **Approval races**: an entry is being saved at the same instant its week is approved. The outcome must be one of two clean states: the entry is in the week and the approver's approval was refused as stale, or the week is approved and the entry was refused. An approved week never contains an entry its approver could not have seen.
- **Double actions**: a week is approved twice, or approved by one person and rejected by another at the same time. Exactly one action takes effect; the other is told the week is no longer submitted.
- **Moving an entry between weeks**: changing an entry's date so it leaves or enters an approved week is refused; both the old and the new week are checked.
- **Self-approval with nobody else available**: in a workspace where the submitter is the only possible approver (for example the only workspace admin), the week stays submitted until another eligible approver exists.
- **Approver no longer eligible**: the stored approver has left the workspace or the project, or been deactivated, before acting. The week is re-routed by the normal rule.
- **Tie for main project**: the project with the most recent entry wins. A week with no entries goes to the default approver, then to workspace admins.
- **Timer edge cases**: a timer left running for more than 24 hours is saved as 1,440 minutes; a timer stopped within a minute is saved as the smallest allowed entry; a timer whose day falls in an approved week cannot be saved and the person is told why; a timer on a work item the person has since lost access to, or whose project turned time tracking off, is discarded with a notice.
- **Timer on two devices**: the timer is the same everywhere; stopping it on one device stops it on all, and a second stop finds nothing to stop.
- **More than a day in a day**: entries for one person on one date that would total more than 24 hours are refused.
- **Time tracking turned off after time was logged**: existing entries stay in timesheets, approvals, reports and exports and can still be corrected or deleted by the usual rules; no new time can be logged.
- **Person leaves a project or the workspace**: their entries are kept; they can no longer log to that project; their running timer and calendar feed (on leaving the workspace) are removed; their submitted weeks can still be approved.
- **Work item deleted with only unapproved time**: allowed after a warning; the unapproved entries are removed with it.
- **Timezone change**: the person's week is worked out in their timezone when an entry is created; later timezone changes do not move existing entries to other days or weeks.
- **Calendar oddities**: recurring events produce one suggestion per occurrence; an event changed or cancelled in the calendar updates or removes its unconverted suggestion; a feed over the size limit, slow to respond, or redirecting too many times is treated as a failed read; a feed that redirects from a public address to an internal one is refused at that hop.
- **Feed response that looks like a web page**: the excerpt is shown as plain text and can never run or render as content in the person's browser or email.
- **Rate missing or changed later**: entries with no applicable rate are shown as unpriced to billing managers; changing a rate with a past effective date changes report figures from then on but never the contents of an export file already produced.
- **Report shared with someone with less access**: the link opens, showing only what that person may see; it may legitimately show different totals from the sender's.
- **Saved report that filters on a project the viewer cannot see**: the filter is applied but the hidden project's name is not shown to that viewer.
- **Reopen after export**: a week in an export that was produced but not marked as sent can be reopened; the already produced file is not changed and shows when it was produced.

## Requirements *(mandatory)*

### Functional Requirements

**Time entries**

- **FR-001**: A time entry MUST record a work item, the person whose time it is, a date, a duration of 1 to 1,440 minutes, an optional description of at most 2,000 characters, a billable flag and its origin (timer, manual, timesheet, calendar, external client).
- **FR-002**: The origin, the approval state and the week an entry belongs to MUST be set by the system, never chosen by the person or client submitting the entry.
- **FR-003**: Time MUST be loggable only on work items whose project has time tracking turned on; otherwise the attempt is refused with a distinct "time tracking disabled" reason that client applications can recognise. Archived and closed work items MUST accept time.
- **FR-004**: A person MUST be able to log time only on work items they can currently open, under the same visibility rules that govern opening the work item (including the restriction of guests to their own work items where the project applies it). This check applies to every route by which time is logged or a work item is referenced.
- **FR-005**: Members and guests MUST be able to log time only as themselves. Project admins MUST additionally be able to log, edit and delete time for other current members of their project, on work items of that project only.
- **FR-006**: A person MUST be able to edit or delete their own entries until the week containing them is approved. Changing an entry's work item MUST be checked as if logging new time on the target work item.
- **FR-007**: Duration input MUST accept the forms `1h 30m`, `1.5` (hours) and `90m`.
- **FR-008**: Entries MUST be rounded to the workspace's rounding increment (1, 5, 6 or 15 minutes) when created or changed, never to less than one increment.
- **FR-009**: The total time for one person on one date MUST NOT exceed 24 hours.
- **FR-010**: Each person MUST have at most one running timer per workspace; starting a timer on another work item stops and saves the running one. The timer MUST be the same on every device the person uses.
- **FR-011**: The work item Time tab MUST be visible to everyone who can open the work item, and MUST show total logged, the estimate when the project uses time estimates, time remaining, and entries newest first with person, date, duration, description and billable flag.
- **FR-012**: External client applications using the public interface MUST be able to list, create, change and delete time entries under exactly the same rules as the web application, acting as the person the credentials belong to.

**Timesheets**

- **FR-013**: There MUST be exactly one timesheet per person per workspace per week (Monday to Sunday, in the person's timezone), created on the first entry or the first time the week is opened.
- **FR-014**: A person MUST be able to view and fill in only their own timesheet.
- **FR-015**: The timesheet MUST list every work item the person logged time on that week plus the rows they added, each row showing identifier, title, state, priority and project. Rows MUST persist for the week even with no hours.
- **FR-016**: Adding a row MUST accept a work-item link, an identifier or a work-item ID and resolve it to a work item in the current workspace. Resolution MUST happen in one place so that the grid, external clients, the week import and calendar pre-fill behave identically.
- **FR-017**: Resolving a reference MUST succeed only for a work item the person can currently open (FR-004). For anything else the response MUST be indistinguishable from "no such work item" and MUST NOT disclose any attribute of the work item or its project.
- **FR-018**: Row search MUST draw on work items the person was assigned, created, commented on or logged time on in the last 30 days and can currently open.
- **FR-019**: Typing in a cell MUST create or update the person's single timesheet-origin entry for that work item and day; cells MUST show the total of all the person's entries for that work item and day. A cell change MUST be accepted only for rows of the person's own timesheet.
- **FR-020**: A person MUST be able to import a week from a file; every line MUST pass the same resolution, access, limit and locking rules as manual entry, with per-line results reported.
- **FR-021**: When a person can no longer open a work item on their timesheet, their own hours MUST remain visible but the work item's details MUST NOT be shown and no time can be added to it.

**Submission and approval**

- **FR-022**: A timesheet MUST be in one of three states: draft, submitted, approved. Submitting is allowed only to its owner and is allowed with zero hours.
- **FR-023**: Each submitted week MUST be routed to one approver: the lead of the project where the person logged the most minutes that week (ties: the project of the most recent entry); if that project has no eligible lead, the workspace's default approver; if there is none, all workspace admins see the week.
- **FR-024**: A person MUST NEVER be the approver of their own week, and MUST NOT be able to approve, reject or reopen their own week in any capacity. Routing skips any candidate who is the week's owner.
- **FR-025**: An approver candidate MUST be an active member of the workspace and, for a project lead, of that project, both when the week is routed and when they act; otherwise routing moves to the next candidate.
- **FR-026**: The expected approver MUST be shown on the timesheet before submission. The approver MUST be fixed at submission, worked out again on resubmission after a rejection, and re-evaluated when edits to a submitted week change its main project.
- **FR-027**: On submission the approver MUST be notified in the app and by email; the owner MUST be notified of approval, rejection and reopening. Notifications MUST NOT contain rates or monetary values.
- **FR-028**: Submitted weeks MUST remain editable by their owner (and by project admins under FR-005) until approved, and every change after submission MUST be recorded in the week's activity and flagged to the approver.
- **FR-029**: Approving and rejecting MUST be available only to the week's approver and to workspace admins (subject to FR-024), only for weeks in the submitted state. Rejecting requires a reason and returns the week to draft.
- **FR-030**: An approval MUST apply to the week exactly as the approver last saw it. If the week changed after the approver loaded it, the approval MUST be refused and the current content shown.
- **FR-031**: Approving MUST mark the week and every entry in it approved in a single all-or-nothing step, recording who approved and when. Under any timing of simultaneous actions, an approved week MUST contain only entries that were part of the approved content, and no entry may be added to, changed in, moved into or out of, or deleted from an approved week by any route.
- **FR-032**: Approve selected MUST apply the single-week approval rules to each selected week independently and report the outcome per week.
- **FR-033**: The Approvals view MUST show each person only the submitted weeks routed to them (all submitted weeks for workspace admins), each with the person, total hours, billable hours and entries grouped by project. For projects the approver is not a member of, only project name, hours and billable hours are shown.
- **FR-034**: Approvers MUST be able to comment on a week; comments are visible to the week's owner, its approver and workspace admins.
- **FR-035**: Only a workspace admin (other than the week's owner) MUST be able to reopen an approved week, returning it and its entries to submitted, and only while the week is not part of an export marked as sent.
- **FR-036**: Deleting a work item or a project that has approved time MUST be refused with a message pointing to that time. Approved time MUST survive a person leaving a project or the workspace.

**Rates and billing permission**

- **FR-037**: The rate card MUST hold, per person, a default bill rate and cost rate with a currency and an effective-from date, plus optional per-project bill-rate overrides. An entry is valued with the rate in effect on its date, the project override taking precedence.
- **FR-038**: The rate card MUST be visible to and editable by billing managers and workspace admins only, and every change MUST be recorded with who made it and when.
- **FR-039**: The billing-manager permission MUST be granted and revoked only by workspace admins; it MUST NOT be changeable through any other member-management or profile route. Grants and revocations MUST be recorded. Losing the permission takes effect immediately everywhere.
- **FR-040**: Bill rates, cost rates and every figure from which they can be derived (entry value, Value, Cost, Margin, amounts) MUST be delivered only to billing managers and workspace admins. For everyone else these figures MUST be absent from the data they receive, not merely hidden on screen, on every surface: Time tab, timesheet, approvals, reports, notifications, activity and external clients.

**Reports**

- **FR-041**: Reports MUST offer three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports defined by a date range, a grouping (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-042**: A report MUST include only time in projects the viewer is currently a member of; workspace admins and billing managers see all projects. Guests see only their own time.
- **FR-043**: Report columns MUST be Hours, Billable hours and Approved hours for everyone, plus Value, Cost and Margin for billing managers and workspace admins only (FR-040). Profitability by project is offered only to billing managers and workspace admins.
- **FR-044**: A report result MAY be reused for up to 10 minutes, but only between viewers entitled to exactly the same projects and columns. A viewer MUST never receive rows or columns prepared for a viewer with broader access. Viewers with the same entitlement opening the same report within that window MUST see identical figures, and the report MUST show when it was computed.
- **FR-045**: Reports MUST be saveable under a name; saved reports appear in the sidebar for workspace members and open by link. Opening a saved or shared report applies FR-042 to FR-044 to the person opening it. Only the report's creator or a workspace admin may change or delete it.
- **FR-046**: Built-in and saved reports MUST open in under 1.5 seconds for 95% of openings in workspaces with up to 2 million time entries.

**Exports**

- **FR-047**: Billing managers and workspace admins, and nobody else, MUST be able to run, list and download exports and mark them as sent. Every export MUST be recorded with who ran it, when, its kind, period and scope.
- **FR-048**: The billing export MUST contain approved billable entries only, for one client or project and one month: date, person, work item, description, hours, bill rate, amount; in a standard layout and a Xero-ready layout.
- **FR-049**: The payout export MUST contain approved hours only, per selected contractor for one month, with cost rate and amount, one file per currency.
- **FR-050**: Exports MUST always be computed from current data, never from reused report results. A produced file MUST NOT change afterwards.
- **FR-051**: Export files MUST be retrievable only through a time-limited download available to the person who ran the export and to others who are billing managers or workspace admins at the time of download. Text supplied by users MUST be written so that spreadsheet applications treat it as text, not formulas. Entries without an applicable rate MUST be listed as unpriced.

**Calendar suggestions**

- **FR-052**: Each person MUST be able to connect one calendar feed per workspace by its web address (web addresses only). Before every read, and at every redirect hop (at most 5), the destination MUST be confirmed to be a public internet address, checked against the address actually contacted; loopback, link-local, private and other internal destinations MUST be refused. The only exception is a destination on the instance's list of calendar servers on its own network (FR-058).
- **FR-053**: The feed address MUST be stored protected, shown back only as its host, and MUST NOT appear in logs, notifications, activity, error text or metrics. Disconnecting MUST remove the address and all unconverted suggestions.
- **FR-054**: Feeds MUST be read about every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now at most once a minute per person. A read MUST be abandoned after 20 seconds or 5 MB.
- **FR-055**: Suggestions MUST be produced for events of the current and previous week, excluding all-day events and events marked free, one per event occurrence, and kept in step with later changes to the event until converted. Suggestions and event details MUST be visible only to the feed's owner.
- **FR-056**: A suggestion MUST be pre-filled with a work item when the event text contains an identifier that resolves under FR-016 and FR-017 for the feed's owner. Converting a suggestion MUST create an entry under the same rules as any other entry and mark the suggestion converted.
- **FR-057**: The calendar panel MUST show the last sync time and, if the last read failed, the response status. For public destinations it MUST also show up to the first 2 KB of the response, to the feed's owner only, as inert plain text. For destinations on the internal-server list, and for failures before any response was received, only a status and a general failure category are shown, never response content or internal network details. After 10 consecutive failures the feed MUST be paused and its owner notified.

**Settings and administration**

- **FR-058**: The list of calendar servers on the customer's own network (host names or address ranges) MUST be usable only on instances whose instance administrator has enabled it, and MUST be unavailable on the multi-tenant Cloud service. Where enabled, it is maintained by workspace admins within whatever bounds the instance administrator sets, MUST never permit loopback or link-local destinations, and changes to it MUST be recorded.
- **FR-059**: Workspace admins, and only they, MUST be able to set the default approver (an active, non-guest workspace member), the rounding increment, and whether calendar suggestions are on (default on). Week start is Monday.
- **FR-060**: Project admins MUST be able to set a project's client name and whether time is billable by default (default yes), next to the existing Time tracking toggle.
- **FR-061**: Instance administrators MUST be able to turn the whole feature on or off; when off, no time-tracking screen or route is available and existing data is retained.

**Activity and measurement**

- **FR-062**: Creating, changing and deleting an entry MUST be recorded in the work item's activity; submitting, approving, rejecting, reopening, re-routing and editing after submission MUST be recorded in the week's activity. Each record names the person who acted and, where different, the person whose time it is, and contains no rates or monetary values.
- **FR-063**: The product MUST measure adoption (projects with time logged each week, entries per active person, share of entries by origin), approval health (submit-to-approve time, rejection rate, reopened weeks), calendar use (feeds connected, suggestions shown and converted, failure rate by status) and report speed and reuse, without recording feed addresses, rates or entry descriptions.

### Key Entities *(include if feature involves data)*

- **Time entry**: a block of one person's time on one work item on one date; duration, description, billable flag, origin, the week it belongs to, and whether it is approved.
- **Timesheet (week)**: one person's week in a workspace; state (draft, submitted, approved), when submitted, its approver, who approved it and when, the reason for the last rejection, comments and activity.
- **Timesheet row**: a work item pinned to a week so it stays on the grid without hours.
- **Running timer**: the single timer a person has running in a workspace: work item and start time.
- **Calendar feed**: a person's connected calendar in a workspace: protected address, host, last sync time, last status, failure excerpt, consecutive failure count, paused flag.
- **Calendar suggestion**: one calendar event occurrence offered as a possible entry: start, end, title, pre-filled work item if any, and the entry it became.
- **Member rate**: a bill rate and cost rate for a person, optionally specific to a project, with currency and effective-from date.
- **Billing-manager permission**: a per-member workspace flag granting rate-card, monetary-column and export abilities.
- **Project time settings**: the existing time-tracking switch, plus client name and billable-by-default.
- **Workspace time settings**: default approver, rounding increment, calendar suggestions on/off, calendar servers on the customer's network.
- **Saved report**: a named report definition (date range, grouping, filters) with its creator.
- **Export**: a billing or payout export: kind, period, scope, who ran it and when, the produced file, and when and by whom it was marked as sent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log time in under 10 seconds from a work item, from a timesheet cell, or from a calendar suggestion.
- **SC-002**: Each person has exactly one timesheet per week covering all their projects; 100% of their entries for that week appear on it.
- **SC-003**: 100% of lines in billing and payout exports come from approved weeks; no unapproved entry ever appears in an export.
- **SC-004**: In access testing across every screen and every data route, people who are not billing managers or workspace admins receive zero rates, values, costs, margins or amounts.
- **SC-005**: In access testing, no person can obtain the title, state, priority or project of a work item they cannot open through any time-tracking route, and cannot tell such a work item from one that does not exist.
- **SC-006**: No week is ever approved by its own author, and no approved week ever contains an entry that was added or changed after the approver last saw it, including under deliberately simultaneous actions.
- **SC-007**: Built-in and saved reports open in under 1.5 seconds for 95% of openings in workspaces with up to 2 million time entries, including 60 people opening the same report within a few minutes; viewers with the same access see identical figures.
- **SC-008**: No calendar feed, however crafted or redirected, causes Plane to contact or reveal content from a destination that is neither on the public internet nor explicitly allowed by the instance administrator.
- **SC-009**: Median time from submission to approval is under 24 hours.
- **SC-010**: At least 80% of report openings during the Monday peak are served from an already computed result.
- **SC-011**: Within one quarter of general availability, support tickets asking how to connect an external time tracker fall by at least 50%, and the share of admins who reconcile time by hand at month end falls from 38% to under 15% among workspaces using the feature.
- **SC-012**: At least 60% of projects with time tracking turned on have one or more entries logged each week.

## Assumptions

**Decisions where the PRD was changed or tightened.** Nobody was available for clarification, so each conflict inside the PRD was resolved toward its stated goals and recorded here for review at planning.

- **Entry value on the Time tab is restricted.** PRD §5.1 and §7.2 show each entry's value (duration × the person's bill rate) to everyone who can open the work item. Value divided by duration is the bill rate, which contradicts Goal 4 and Petrel's requirement. Value is shown only to billing managers and workspace admins (FR-011, FR-040). Kestrel's leads who need running client cost should be made billing managers.
- **The report Value column is restricted.** PRD §5.5 gives Value to every viewer; grouped by person it reveals bill rates. Value joins Cost and Margin as billing-manager/admin-only, and Profitability by project is offered only to them (FR-043).
- **Pasted work-item references are access-checked.** PRD §5.2 and §7.2 let any workspace member or guest paste "any" link, identifier or ID and get back title, state, priority and project. That would let a guest read work items in projects they are not in. References resolve only for work items the person can open, with a uniform "not found" otherwise (FR-016, FR-017). The same applies to calendar pre-fill, the week import, the timer and entry edits.
- **No self-approval.** PRD §7.4 routes a week to the lead of the person's main project, and leads are often the contractors being paid; any member can also create a project and lead it. Without a rule, people would approve their own payable hours. Nobody can approve their own week, including workspace admins (FR-024). A workspace whose only eligible approver is the submitter cannot approve that week until another approver exists; this is accepted for v1.
- **Routing follows the week's content.** Because submitted weeks stay editable, the approver is re-evaluated when edits change the main project (FR-026), so a week cannot be submitted to one lead and then filled with another project's hours.
- **Approval applies to what was reviewed.** PRD §7.4 has the Approvals page load once and entry writes merely check-then-save. Approval is refused if the week changed since the approver loaded it, and approval and entry changes cannot interleave (FR-030, FR-031). Halcyon's "no recall" wish is kept: authors still edit freely until approval.
- **Routing collusion is only partly addressed.** Two people can still lead projects and approve each other's weeks. The mitigations in v1 are the audit trail, the changed-after-submission flag, and workspace admins seeing all weeks. Per-project approval was not adopted because the PRD asks for one approver per week.
- **Approvers see limited detail outside their projects** (FR-033), since one approver signs off time in projects they may not belong to.
- **Report results are shared only between viewers with the same access.** PRD §7.5 stores one result per report while applying the viewer's project scope and monetary columns during computation, so the first viewer's result (for example a billing manager's) would be served to everyone. "Everybody sees the same numbers" is honoured for people with the same access (FR-044); a lead with narrower project membership may see different totals.
- **Saved reports are editable by their creator and workspace admins only** (PRD allowed any member to change them). Guests see reports over their own time only.
- **Private-network calendar servers are an instance-level capability.** PRD §10 lets workspace admins list hosts or ranges that skip the public-address check. On Cloud, any customer's admin could then point Plane at internal systems and read responses through the failure excerpt. The list works only where the instance administrator enables it and never on Cloud (FR-058). Consequence: Kestrel's Nextcloud, which resolves to private addresses, cannot be read from Cloud unless published at a public address; Norrland (self-managed) is unaffected. This narrows Goal 6 for this one setting.
- **Redirects are checked hop by hop**, not only the first address (PRD §7.3 checked only the feed host before following up to 5 redirects).
- **Failure excerpts are limited.** The 2 KB excerpt is shown for public destinations only, to the feed owner only, as plain text. For internal-list servers only the status is shown, since otherwise any member or guest could read pages from an allowed internal host by entering its address as a "calendar".
- **Export downloads re-check permission** and expire, rather than relying on an emailed link alone, and exported text is neutralised against spreadsheet formulas (FR-051).
- **Project deletion with approved time is refused**, extending the PRD's work-item rule (FR-036).

**PRD open questions, decided for v1.**

- The timer is kept server-side and follows the person across browsers and devices; the most recent action wins, and one timer per person per workspace.
- No "non-billable reason" picklist in v1.
- Payout exports produce one file per currency.
- Week start is Monday only.
- Logged time is not shown on cycle and module progress charts in v1.

**Other defaults chosen.**

- A "contractor" for the payout export is any person the billing manager selects for it; there is no separate contractor flag in v1. The default selection is people with a cost rate who logged approved time in the month.
- Rounding is to the nearest increment, with a minimum of one increment.
- Entries may be dated in the past or within the current week, not beyond it.
- Converting a calendar suggestion leaves the entry description empty unless the person chooses to include the event title, so private meeting titles are not published to the work item by a single click.
- A default approver must be a non-guest workspace member. Project leads may be any project member, including guests, as today.
- Billing managers can be of any workspace role, as the PRD states, and then see all projects' time in reports.
- Rate changes with a past effective date are allowed and audited; they affect future report figures and future exports, not files already produced.
- Existing notification, export-delivery, permission and activity mechanisms of the product are reused; time estimates and story points are unchanged apart from showing logged versus estimate.
- Out of scope: invoicing, payments, tax, employee payroll, automatic activity capture, writing to calendars, and mobile-app-specific screens.
- Dates in the PRD (beta 2027-02-22, GA 2027-04-12, self-managed 1.14) are delivery targets, not requirements of this specification.
