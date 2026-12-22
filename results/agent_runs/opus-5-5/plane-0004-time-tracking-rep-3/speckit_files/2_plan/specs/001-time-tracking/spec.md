# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Time Tracking — Worklogs, Timesheets & Billable Reports' (doc rev 5, 2026-12-04): worklogs on work items (timer, manual entries, Time tab), a weekly workspace-level timesheet, calendar-feed suggestions, submit & approve workflow with locking, a private rate card, utilization/profitability reports with a shared result cache, and billing and contractor-payout exports built from approved time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest working in a project with time tracking turned on opens a work item and records time against it, either by starting a timer and stopping it when done, or by typing a duration and date into a "Log time" form. The work item's **Time** tab (replacing today's "Worklog" empty state) shows a totals bar (logged, estimate if the project uses time estimates, remaining) and the list of entries, newest first.

**Why this priority**: Without entries nothing else (timesheets, approvals, reports, exports) has data. This is the smallest slice that replaces a second tool for teams that "just want to know where the sprint went".

**Independent Test**: Turn time tracking on for a project, log time via timer and via manual form on one work item, and verify the entries, totals and permissions on the Time tab — no timesheet, approval or rate features required.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a member viewing one of its work items, **When** they start the timer, **Then** a running timer for that work item is shown in the work-item header and in the workspace header (e.g. "⏱ KF-142 · 00:14:32"), and it keeps running if they reload the page or open Plane in another browser.
2. **Given** a running timer, **When** the person stops it, **Then** a form opens pre-filled with the elapsed duration (editable), an empty description and a Billable toggle defaulting to the project's "Billable by default" setting; saving creates one entry with source "timer".
3. **Given** a running timer on work item A, **When** the person starts a timer on work item B, **Then** the timer on A is stopped and saved as an entry, and a new timer runs on B.
4. **Given** the Time tab, **When** the person clicks **Log time** and enters `1h 30m`, `1.5` or `90m` with a date, **Then** an entry of 90 minutes is created for themselves with source "manual".
5. **Given** a project with time tracking off, **When** anyone tries to log time on one of its work items (UI or API), **Then** the request is refused with the error code `time_tracking_disabled` and no entry is created.
6. **Given** an archived or completed work item in a project with time tracking on, **When** a project member logs time on it, **Then** the entry is accepted.
7. **Given** a project member who is not a project admin, **When** they try to log or edit time for another person, **Then** the request is refused; **Given** a project admin, **When** they log or edit time for a member of that same project, **Then** it succeeds and the entry records who entered it.
8. **Given** a viewer who is not a billing manager or workspace admin, **When** they open the Time tab, **Then** they see hours only — no monetary value per entry or in totals; **Given** a billing manager or workspace admin, **Then** each entry also shows its value (duration × the person's bill rate effective on the entry's date).
9. **Given** a project guest who can only see work items they created (project setting "guests can view all work items" off), **When** they try to read or log time on a work item they cannot open, **Then** the request is refused as if the work item did not exist.

---

### User Story 2 - Fill in the weekly timesheet (Priority: P1)

A person opens **Time → My timesheet**, sees the current week as a grid (Mon–Sun columns, work-item rows, hours in cells) across all their projects, adds rows from recently touched work items or by pasting a work-item link, identifier or UUID, and types hours into cells.

**Why this priority**: The weekly grid is where most time is entered (goal: under 10 seconds per entry) and is the unit that gets approved.

**Independent Test**: With Story 1 in place, open the timesheet for a week, add rows by search, by pasted link, by identifier and by UUID, type hours, and verify that the grid and the work items' Time tabs agree.

**Acceptance Scenarios**:

1. **Given** a person with entries on three work items this week, **When** they open My timesheet, **Then** the grid shows those three rows with the entries summed into the right day cells, plus any empty rows they previously added for that week.
2. **Given** the Add row box, **When** the person types text, **Then** suggestions come from work items they were assigned to, created, commented on or logged time on in the last 30 days, limited to projects they can currently access.
3. **Given** the Add row box, **When** the person pastes `https://<host>/<workspace>/browse/KF-142/`, `KF-142` or the work item's UUID, **Then** the row is added showing identifier, title, state, priority and project, exactly as the peek-overview header does.
4. **Given** a pasted link/identifier/UUID for a work item in a project the person is not a member of, that belongs to another workspace, that a guest is not allowed to see, or that does not exist, **When** they add it, **Then** the system returns the same "work item not found" response in every case and reveals no title, state, priority or project.
5. **Given** a work item whose project has time tracking off, **When** the person adds it as a row, **Then** the row is refused with `time_tracking_disabled`.
6. **Given** a row with no entries yet, **When** the person types `2` into Tuesday, **Then** a single "timesheet" entry of 120 minutes is created for that work item and day; typing `1.5` later updates the same entry to 90 minutes; clearing the cell removes it.
7. **Given** a cell that already contains timer or manual entries, **When** the person views it, **Then** the cell shows the sum of all entries for that day, and editing the cell changes only their "timesheet" entry for that day (other entries are edited from the cell's detail or the Time tab).
8. **Given** a row with no hours, **When** the person reloads the week, **Then** the row is still there (rows persist for the week).
9. **Given** a request that names a row or entry belonging to someone else's timesheet, **When** a non-admin submits it, **Then** it is refused and nothing changes.

---

### User Story 3 - Submit a week and get it approved (Priority: P1)

The person submits their week; it is routed to one approver (the lead of the project they spent most time on that week); the approver reviews the week in **Time → Approvals**, comments, rejects with a reason, or approves. Approved weeks and their entries are locked.

**Why this priority**: Approved weeks are the single source of truth for billing and payouts; without approval there is nothing exportable.

**Independent Test**: With Stories 1–2, submit a week, verify routing and notifications, approve/reject as the approver and as a workspace admin, and verify locking.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** the person views it, **Then** the timesheet shows who it would go to ("Goes to: Ana Ruiz") or "Workspace admins" when no single approver applies.
2. **Given** a draft week (including one with zero hours), **When** the person clicks **Submit week**, **Then** the week becomes "submitted", the approver is computed and stored, and the approver is notified in-app and by email.
3. **Given** a submitted week, **When** its author edits entries, **Then** edits are accepted, recorded in the week's activity, and the approval card shows that the week changed since submission.
4. **Given** an approver viewing a week card, **When** the author changes the week before the approver clicks **Approve**, **Then** the approval is refused with "this week changed since you opened it" and the refreshed card is shown; the approver never approves content they have not seen.
5. **Given** an approver, **When** they click **Reject** without a reason, **Then** the action is refused; with a reason, the week returns to "draft", the author is notified with the reason, and on resubmission the approver is recomputed.
6. **Given** an approver with 12 submitted weeks, **When** they select several and click **Approve selected**, **Then** each selected week is approved individually and the result per week (approved / changed since opened / no longer pending) is shown.
7. **Given** an approved week, **When** anyone (author, project admin, API client, timer stop, calendar conversion, grid edit, work-item deletion) tries to create, edit or delete an entry in it, **Then** the change is refused with a message pointing to the approved week.
8. **Given** an approved week not included in any export marked as sent, **When** a workspace admin clicks **Reopen**, **Then** the week returns to "submitted" and its entries are editable again; **When** it is in a sent export, **Then** Reopen is refused.
9. **Given** a person who would otherwise be routed to themselves as approver (they lead the project they logged most time on, or they are the workspace's default approver), **When** they submit, **Then** the week is routed to the next rule (default approver, then workspace admins) and they can never approve or reject their own week — not even as a workspace admin.
10. **Given** a person who is neither the stored approver nor a workspace admin, **When** they try to approve or reject a week, **Then** the action is refused.

---

### User Story 4 - Maintain the rate card and keep rates private (Priority: P2)

A billing manager or workspace admin maintains default bill and cost rates per person and per-project bill-rate overrides, each with an effective-from date. Everyone else works in hours and never sees anything that reveals a rate.

**Why this priority**: Rates are required for value, profitability and exports, and privacy of rates is an explicit product goal (Petrel: "Only finance should see what people cost").

**Independent Test**: As admin, grant billing manager to one member, enter rates with two effective dates, and verify which roles can see the rate card, entry values, report value/cost/margin columns and exports.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they toggle "Billing manager" for a member in Settings → Members, **Then** that member can open Settings → Billing rates; billing managers cannot grant or revoke the flag themselves.
2. **Given** a person with a bill rate of 100 effective 2027-01-01 and 120 effective 2027-03-01, **When** entries dated 2027-02-28 and 2027-03-01 are valued, **Then** they use 100 and 120 respectively.
3. **Given** a per-project bill-rate override for that person, **When** their entries on that project are valued, **Then** the override is used instead of the default bill rate; cost uses the person's cost rate.
4. **Given** a member, guest or project lead who is neither billing manager nor workspace admin, **When** they request the rate card, entry values, Value/Cost/Margin report columns or an export, **Then** none of it is returned (the request is refused or the fields are absent, never zeroed or masked in a way that still allows inference).

---

### User Story 5 - Reports for leads and finance (Priority: P2)

Leads and finance open built-in reports (Utilization by person, Hours by project, Profitability by project) or build custom reports by date range, grouping and filters; save and share them. Popular reports open instantly at peak time.

**Why this priority**: Answers "where did our time go" and "are we making money on this client"; needed for the Monday review, but depends on entries existing.

**Independent Test**: With seeded entries across projects, run each built-in report as a regular member, project lead, billing manager and admin; save and share a report; verify scoping, columns and response time.

**Acceptance Scenarios**:

1. **Given** a member of projects A and B in a workspace with projects A–E, **When** they open any report, **Then** rows and totals include only time from A and B, and the columns are Hours, Billable hours and Approved hours.
2. **Given** a billing manager or workspace admin, **When** they open the same report, **Then** it includes all projects and additionally shows Value, Cost and Margin.
3. **Given** a saved report shared by a billing manager, **When** a regular member opens the shared link, **Then** they see the report computed within their own scope and without monetary columns — never the billing manager's numbers.
4. **Given** 60 people with the same scope opening the same saved report within a few minutes, **When** each opens it, **Then** each sees identical figures and the report opens in under 1.5 s at the 95th percentile, with an "as of <time>" indicator showing when the figures were computed (at most 10 minutes old).
5. **Given** a custom report, **When** the person groups by project / person / client / week / label and filters by project, person, billable or approval status, **Then** totals match the sum of the underlying entries within their scope.

---

### User Story 6 - Billing and payout exports (Priority: P2)

Billing managers and workspace admins produce a monthly billing export per client or project (CSV or Xero-ready CSV) and a monthly payout export per contractor, built only from approved time, and mark exports as sent.

**Why this priority**: The finance outcome that justifies the feature for agencies (Kestrel), but it requires approvals and rates first.

**Independent Test**: With approved and unapproved weeks and rates in place, run both exports for a month and verify contents, permissions, delivery and the "marked as sent" lock on reopening.

**Acceptance Scenarios**:

1. **Given** a month with approved and unapproved entries, **When** a billing manager runs a billing export for client "Kestrel Client X", **Then** the file contains only approved billable entries of that client's projects in that month with date, person, work item, description, hours, bill rate and amount.
2. **Given** the same month, **When** they run a payout export, **Then** it lists approved hours per contractor × that contractor's cost rate effective on each entry's date, with one file per currency when contractors have different currencies.
3. **Given** an export is ready, **When** it completes, **Then** the requester receives a time-limited download link that only works for billing managers and workspace admins of that workspace, and the export is recorded with who ran it and when.
4. **Given** an export, **When** a billing manager marks it as sent, **Then** weeks included in it can no longer be reopened.
5. **Given** a regular member, **When** they try to run, list or download exports, **Then** the request is refused.

---

### User Story 7 - Calendar suggestions (Priority: P3)

A person connects their calendar's ICS address (Google secret address, Outlook published calendar, iCloud public calendar, Nextcloud/SOGo, on-prem Exchange OWA publishing). Meetings of the visible week appear as grey suggestion chips in the timesheet's day columns; one click turns a suggestion into an entry.

**Why this priority**: Strong adoption driver for meeting-heavy teams (Norrland) but not required for the core log → approve → export loop.

**Independent Test**: Connect a test feed with timed, all-day, free and identifier-tagged events; verify suggestions, conversion, sync status, failure diagnostics and disconnect.

**Acceptance Scenarios**:

1. **Given** a person pastes an ICS address, **When** it is saved, **Then** only the host is ever shown back to them (never the full URL), and a first read is queued.
2. **Given** a feed with a timed busy event titled "KF-142 workshop" this week, **When** suggestions are generated, **Then** a chip appears on that day pre-filled with KF-142 (only if the person can access KF-142; otherwise no work item is pre-filled) and the event's duration.
3. **Given** all-day events and events marked "free", **When** suggestions are generated, **Then** none are created for them; only events of the current and previous week produce suggestions.
4. **Given** a suggestion, **When** the person clicks it and confirms the work item, **Then** an entry with source "calendar" is created and the suggestion is marked converted; converting it again does nothing.
5. **Given** the feed responds with an HTTP error or non-calendar content (e.g. an expired link or a login page), **When** the panel is opened, **Then** it shows the last successful sync time, the HTTP status or error name, and up to the first 2 KB of the response as plain, non-rendered text.
6. **Given** a feed whose address, or any redirect hop, resolves to a private, loopback, link-local or otherwise internal network address not on the workspace's "Calendar servers on your network" list, **When** a read is attempted, **Then** no request is sent to that address and the panel shows "blocked: address not allowed" with no response excerpt.
7. **Given** the person clicks **Sync now** twice within a minute, **Then** the second click is refused with the time until the next allowed sync.
8. **Given** 10 consecutive failed reads, **When** the 10th fails, **Then** the feed is paused and the person is notified; reconnecting or Sync now resumes it.
9. **Given** the person disconnects, **Then** the stored address and all unconverted suggestions are removed; converted entries remain.

---

### User Story 8 - Workspace and project time-tracking settings (Priority: P3)

Workspace admins configure Default approver, rounding, calendar suggestions on/off and "Calendar servers on your network". Project admins set Time tracking on/off, Client name and Billable by default.

**Why this priority**: Defaults make the feature usable out of the box; settings tune it for partners.

**Independent Test**: Change each setting and verify its effect on routing, rounding, calendar availability, private-network fetching and billable defaults.

**Acceptance Scenarios**:

1. **Given** rounding set to 15 minutes, **When** a 7-minute entry is saved, **Then** it is stored rounded to the nearest 15-minute increment, with a minimum of one increment (15 minutes).
2. **Given** calendar suggestions turned off, **Then** the Calendar panel is hidden, scheduled reads stop and existing unconverted suggestions are hidden.
3. **Given** a workspace admin adds `exchange.norrland.local` / `10.20.0.0/16` to "Calendar servers on your network", **When** a feed on that host is read, **Then** it is fetched even though it resolves to a private address; a feed on any other private address remains blocked.
4. **Given** a non-admin, **When** they try to change workspace time-tracking settings, **Then** the change is refused.

---

### Edge Cases

- **Timer across days / very long timers**: a timer that runs past midnight or longer than 24 hours is saved as one entry on the start date capped at 1,440 minutes; the stop form shows the cap so the person can split the remainder manually.
- **Timer in an approved week**: stopping a timer whose start date falls in an approved week is refused; the form lets the person pick a date in an open week.
- **Timer on a work item that becomes inaccessible**: if the person lost access to the project or time tracking was turned off while the timer ran, stopping discards the timer and explains why; nothing is saved.
- **Two browsers**: the timer is server-side; starting in one browser while another shows a stale timer updates both on next refresh; stop is idempotent (a second stop does nothing).
- **Daily total over 24 h**: a single entry is limited to 1–1,440 minutes; the grid warns (does not block) when a day's total exceeds 24 hours across entries.
- **Timezone**: the week and entry dates are in the person's profile timezone; changing timezone does not move existing entries.
- **Approver changes after submission**: if the stored approver leaves the workspace, loses project-lead status or is deactivated, the week falls back to the Default approver (if not the author) and otherwise to workspace admins; it never becomes un-approvable.
- **Routing tie-break**: equal minutes in two projects → project of the most recent entry; zero-hour week → Default approver, otherwise workspace admins.
- **Guests as approvers**: a project lead who is a workspace guest can approve weeks routed to them (Kestrel's contractor-led projects) but sees only the week cards routed to them, not other people's timesheets.
- **Deleting a work item, project or member with approved time**: deleting a work item or project that has approved time is refused with a message pointing to the approved weeks; removing a member from the workspace keeps their entries and timesheets for reporting and exports.
- **Moving a work item to another project**: entries stay attached to the work item; reports attribute them to the work item's project at the time the entry was logged.
- **Project time tracking turned off later**: existing entries remain visible and reportable; new entries are refused.
- **Rate missing**: entries with no effective rate show value/amount as "no rate" in reports and exports and the export lists them in a warnings section rather than valuing them at zero.
- **Duplicate pasted rows**: adding a work item that is already a row returns the existing row.
- **Calendar feed too large or slow**: responses over 5 MB or slower than 20 s fail with a clear status; recurring events expand only within the current and previous week; a recurring-event instance is identified by event UID + recurrence id, so re-syncs update, not duplicate, suggestions.
- **Report cache vs. edits**: figures in reports may be up to 10 minutes old (shown via "as of"); exports always read live data.
- **Concurrent approve and edit**: an edit that arrives while approval is in progress either lands before approval (and causes approval to be refused as "changed since opened") or is refused as locked; no edit is ever silently included in or lost from an approved week.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: A time entry MUST have a work item, a person (whose time it is), a date, a duration in whole minutes from 1 to 1,440, an optional description of at most 2,000 characters, a billable flag, a source (timer, manual, timesheet, calendar, api) and who created it.
- **FR-002**: The system MUST allow at most one running timer per person per workspace; starting a timer on another work item MUST stop and save the running one. The running timer MUST be visible across browsers and devices.
- **FR-003**: Time MUST only be loggable on work items whose project has time tracking turned on; otherwise the system MUST refuse with error code `time_tracking_disabled`. Archived and completed work items MUST accept time.
- **FR-004**: Members and guests MUST only be able to log, edit or delete time for themselves, and only on work items they are allowed to open (including guest visibility restrictions). Project admins MUST additionally be able to log or edit time for any current member of that same project, and only on that project's work items.
- **FR-005**: People MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-006**: The public API MUST expose time entries (list, create, update, delete) under the same rules (FR-001–FR-005, FR-018) as the app, authenticated as the calling user; entries created through it have source "api".
- **FR-007**: Duration input MUST accept `1h 30m`, `1h`, `30m`, `90m`, `1.5` (hours) and `1:30`, and reject anything that is not a positive duration within limits with a clear message.
- **FR-008**: The work item's Time tab MUST be visible to everyone who can open the work item and MUST show a totals bar (logged; estimate and remaining when the project uses time estimates) and entries newest first with avatar, date, duration, description and billable flag.
- **FR-009**: Monetary values (per-entry value, totals in currency) MUST be shown only to billing managers and workspace admins. For everyone else the Time tab, timesheet, approvals and API responses MUST contain no rate, value, amount, cost or margin field.

**Timesheets**

- **FR-010**: The system MUST keep one timesheet per person per ISO week (Monday start, in the person's timezone), created when the week is first opened or the first entry in it is saved.
- **FR-011**: The grid MUST list every work item the person logged time on that week plus rows they added; rows MUST persist for the week even with no hours.
- **FR-012**: Adding a row MUST accept a work-item link, an identifier (`PROJ-123`) or a work-item UUID, resolved by the server the same way for the grid, the API and the CSV import of a week, and return identifier, title, state, priority and project.
- **FR-013**: Work-item resolution (FR-012, row search, calendar pre-fill, CSV import) MUST only resolve work items in the current workspace that the requesting person is allowed to open (project membership and guest visibility). Unresolvable, inaccessible and cross-workspace items MUST produce an identical "not found" result that reveals no work-item details.
- **FR-014**: Typing hours into a cell MUST create, update or (when cleared) delete the person's single "timesheet"-source entry for that work item and day; the cell MUST display the sum of all of the person's entries for that work item and day.
- **FR-015**: Timesheet reads and writes MUST be limited to the person's own timesheet; every row and entry referenced in a write MUST belong to that timesheet.
- **FR-016**: Submitting a week MUST be allowed with zero hours.
- **FR-017**: The system MUST support importing a week from CSV (Harvest-style: date, work item reference, hours, notes) into the person's own timesheet, applying the same validation, resolution and locking rules as manual entry and reporting rejected lines.

**Calendar suggestions**

- **FR-018**: Each person MUST be able to connect at most one calendar feed per workspace. The address MUST be stored encrypted and never returned in full to anyone (including admins); only the host is shown.
- **FR-019**: Feeds MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on **Sync now**, limited to once per minute per feed.
- **FR-020**: Suggestions MUST be generated for timed events of the current and previous week, excluding all-day events and events marked free; re-reads MUST update existing suggestions rather than duplicate them.
- **FR-021**: When an event's title or description contains a work-item identifier the person can access, the suggestion MUST be pre-filled with that work item.
- **FR-022**: Feed reads MUST only contact public internet addresses, except hosts or address ranges an admin listed under "Calendar servers on your network". This check MUST apply to the initial address and to every redirect hop (at most 5 redirects), and to the address actually connected to (not only the name looked up earlier). Only http and https feed addresses are allowed (webcal:// is accepted and treated as https).
- **FR-023**: Reads MUST time out after 20 seconds and stop after 5 MB.
- **FR-024**: The calendar panel MUST show the last successful sync time and, when the last read failed, the HTTP status or error name and up to the first 2 KB of the response body, displayed as inert plain text. When a read was blocked by FR-022, no excerpt MUST be stored or shown.
- **FR-025**: After 10 consecutive failed reads the feed MUST be paused and the person notified; Sync now or reconnecting resumes it.
- **FR-026**: Disconnecting MUST remove the stored address and all unconverted suggestions.
- **FR-027**: Workspace admins MUST be able to turn calendar suggestions off for the workspace (default on).

**Approval**

- **FR-028**: At submission the system MUST compute and store one approver: the lead of the project where the person logged the most minutes that week (tie: project of the most recent entry); if that project has no lead, the workspace's Default approver; if none, all workspace admins. If a rule yields the timesheet's own author, the next rule MUST be used. The approver is recomputed on resubmission after rejection.
- **FR-029**: The prospective approver MUST be shown on the timesheet before submission.
- **FR-030**: Submitting MUST notify the approver(s) in-app and by email; rejecting MUST notify the author with the reason; approving MUST notify the author.
- **FR-031**: Approve and Reject MUST be available only to the week's stored approver and to workspace admins, and MUST NOT be available to the week's own author under any role.
- **FR-032**: Approve MUST only succeed on a submitted week whose content is unchanged since the approver loaded it; it MUST atomically set the week and every entry in it to approved and record who approved and when. Entry writes MUST be checked against the approved state atomically so no write can land in an approved week.
- **FR-033**: Reject MUST require a non-empty reason and return the week to draft.
- **FR-034**: **Approve selected** MUST apply Approve to each selected week independently and report the outcome per week.
- **FR-035**: Submitted weeks MUST remain editable by their author (and project admins per FR-004); edits after submission MUST be recorded in the week's activity and flagged on the approval card.
- **FR-036**: Approved entries MUST NOT be created, edited or deleted by any path (grid, Time tab, API, timer stop, calendar conversion, CSV import, project-admin edits). Deleting a work item or project with approved time MUST be refused with a message pointing to the time.
- **FR-037**: Only workspace admins MUST be able to reopen an approved week (back to submitted), and only while it is not included in an export marked as sent.
- **FR-038**: The Approvals page MUST show one card per submitted week routed to the viewer (all submitted weeks for workspace admins, excluding their own) with person, total hours, billable hours and entries grouped by project, and allow comments on the week.
- **FR-039**: Approvers who are not workspace admins MUST see only the weeks routed to them.

**Rates**

- **FR-040**: The rate card MUST hold, per person, a default bill rate and cost rate with a currency, plus optional per-project bill-rate overrides, each with an effective-from date; an entry MUST be valued with the rate effective on its date (project override first, then default).
- **FR-041**: The rate card MUST be visible to and editable by billing managers and workspace admins only. Only workspace admins MUST be able to grant or revoke the billing-manager flag.
- **FR-042**: Changes to the rate card and to the billing-manager flag MUST be recorded with who changed what and when.

**Reports & exports**

- **FR-043**: The system MUST offer three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports with date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-044**: Reports MUST include only projects the viewer is a member of, and for guests only work items they can open; workspace admins and billing managers see all projects. Hours, Billable hours and Approved hours are shown to all; Value, Cost and Margin only to billing managers and workspace admins.
- **FR-045**: Reports MUST be computed per viewer scope: any reuse of previously computed results MUST be limited to viewers with the identical scope (same visible projects and same column permissions). A shared or saved report link MUST never reveal results computed for another scope.
- **FR-046**: Built-in and saved reports MUST open in under 1.5 s at p95 for workspaces with up to 2 million time entries, and figures may be at most 10 minutes old, with the computation time shown to the viewer.
- **FR-047**: Saved reports MUST be nameable and visible to everyone in the workspace; only the creator, billing managers and workspace admins can edit or delete them.
- **FR-048**: Billing exports (by client or project and month; CSV or Xero-ready CSV) and payout exports (approved hours per contractor for a month × their cost rate) MUST include approved entries only and read live data.
- **FR-049**: Exports MUST be runnable, listable and downloadable only by billing managers and workspace admins; download links MUST be time-limited; each export MUST be recorded with who ran it, when, its kind, period and scope; exports MUST be markable as sent.
- **FR-050**: Payout exports MUST produce one file per currency when contractors have different currencies.

**Settings, activity & rollout**

- **FR-051**: Workspace admins MUST be able to set Default approver, rounding (1, 5, 6 or 15 minutes), calendar suggestions on/off and "Calendar servers on your network" (hostnames or CIDR ranges); week start is fixed to Monday in v1.
- **FR-052**: Project admins MUST be able to set Time tracking on/off (existing toggle), Client name and Billable by default (default on).
- **FR-053**: Entry create/update/delete MUST be recorded in the work item's activity; submit, approve, reject, reopen and post-submission edits MUST be recorded in the week's activity. Activity visible to non-billing roles MUST NOT include monetary values.
- **FR-054**: The whole feature MUST be controllable by an instance-level "Time tracking" feature flag (on by default from self-managed 1.14), and behave the same on Cloud and self-managed.
- **FR-055**: Workspace members and guests who leave or are removed MUST lose access to time-tracking actions immediately; their existing entries remain for reports and exports.

### Key Entities

- **Time entry**: minutes logged by a person on a work item on a date; billable flag, description, source, who entered it, approval status mirroring its week.
- **Timesheet (week)**: one per person per ISO week in a workspace; status draft → submitted → approved (reject returns to draft, admin reopen returns approved to submitted); stored approver, submission/approval timestamps, approved-by, reject reason, a version that changes on every content change.
- **Timesheet row**: a work item pinned to a person's week, kept even with no hours, with sort order.
- **Running timer**: at most one per person per workspace; work item and start time.
- **Calendar feed**: one per person per workspace; encrypted address, host, last sync time, last status, response excerpt, consecutive failure count, paused flag.
- **Calendar suggestion**: an event instance (event id + recurrence id) with start/end, title, optional pre-filled work item and the entry it was converted into.
- **Member rate**: per person, optional project, bill rate, cost rate, currency, effective-from date.
- **Billing manager flag**: per workspace membership.
- **Project time settings**: client name, billable by default (plus existing time tracking toggle).
- **Workspace time settings**: default approver, rounding, calendar suggestions toggle, allowed private calendar servers.
- **Saved report**: name, definition (date range, grouping, filters), creator.
- **Time export**: kind (billing/payout), period, scope, file, who ran it, when, marked-sent time.
- **Timesheet activity**: who did what to a week and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log a time entry in under 10 seconds from the work item (timer or Log time), the timesheet grid, or a calendar suggestion, in moderated usability tests with at least 8 participants.
- **SC-002**: Built-in and saved reports open in under 1.5 seconds at the 95th percentile on a workspace with 2 million entries, including 60 people opening the same report within 5 minutes.
- **SC-003**: 100% of entries in billing and payout exports belong to approved weeks; verified by reconciliation of every export during beta.
- **SC-004**: In a permission audit of every screen, API response, notification, activity entry and export, no person without billing-manager or workspace-admin rights can obtain any rate, value, cost or margin, and no person obtains hours or work-item details from projects or work items they cannot open.
- **SC-005**: No timesheet is ever approved by its own author (0 occurrences in audit logs during beta).
- **SC-006**: Median time from submission to approval is under 24 hours for design-partner workspaces during beta.
- **SC-007**: At least 70% of design partners' active project members log time in Plane weekly by the end of beta, and Kestrel retires their external time tool for client projects.
- **SC-008**: Calendar-feed problems (expired links, login pages, blocked hosts) are self-diagnosable from the panel: fewer than 5% of connected feeds generate a support ticket during beta.
- **SC-009**: Feed reads never reach an internal address that is not on the workspace's allowed list (verified by security testing including redirects and DNS changes).
- **SC-010**: Report cache hit ratio is above 80% on Monday mornings for design partners, with zero cross-scope result reuse.

## Assumptions

Decisions made without stakeholder input (no one was available for clarification); each resolves an ambiguity or a conflict in the PRD.

- **Entry value on the Time tab is restricted (PRD §5.1 vs Goal 4).** The PRD shows "value (duration × that person's bill rate)" on every entry to everyone who can open the work item, but Goal 4 and FR-20 say rates and "anything that reveals them" are visible only to billing managers and workspace admins; value ÷ duration reveals the bill rate. Goal 4 wins: values are shown only to billing managers and workspace admins (FR-009). Leads who need client cost in real time can be made billing managers.
- **Report result reuse is per viewer scope (PRD §7.5).** The PRD caches results under the report id or a hash of the definition only, while project scope and Cost/Margin columns depend on the viewer; a shared key would show a billing manager's Cost/Margin and all-project rows to the next member who opens the link. Results are reused only among viewers with identical scope (FR-045). Halcyon's "everyone sees the same numbers" holds within a scope, which is what their leads share.
- **No self-approval (PRD §7.4).** Any workspace member can create a project, become its admin and set themselves lead, and contractors lead most of Kestrel's projects — so the routing rule as written would let people approve their own (paid) hours. Routing skips the author and the author can never approve their own week, even as workspace admin (FR-028, FR-031). Workspace admins' own weeks go to the Default approver or another admin.
- **Approve only what was seen (PRD §5.4/§7.4).** Because submitted weeks stay editable and the Approvals queue is loaded once, an approver could otherwise approve content changed after they reviewed it. Approval is refused if the week changed since it was loaded, and approval and entry writes are atomic with respect to each other (FR-032).
- **Row resolution respects access (PRD §5.2/FR-8).** Resolving "any" link, identifier or UUID at workspace level would expose titles/states/projects of work items in private projects or hidden from guests. Resolution is limited to work items the person can open, with indistinguishable "not found" responses (FR-013).
- **Calendar fetching is checked at every hop (PRD §7.3).** The PRD checks the feed host once but follows up to 5 redirects and shows the first 2 KB of responses, which would let a person read internal services via a redirect or DNS change. Every hop and the actual connected address are checked; blocked reads store no excerpt; excerpts are inert text (FR-022, FR-024). The private-network allowlist is admin-controlled and applies only to listed hosts/ranges.
- **Project admins edit others' time only within their project** and only for current members of that project (FR-004); entries record who entered them.
- **Guest leads** may approve weeks routed to them and see only those weeks; guest visibility rules (`guests can view all work items` off) also apply to the Time tab, row resolution and reports.
- **Timer across browsers** (PRD open question 1): server-side timer, last action wins, stop is idempotent.
- **Non-billable reason picklist** (open question 2): out of scope for v1.
- **Payout currencies** (open question 3): one file per currency.
- **Week start** (open question 4): Monday only in v1.
- **Cycle/module progress charts** (open question 5): logged time is not shown there in v1.
- **Rounding** rounds to the nearest increment with a minimum of one increment; the default is 1 minute (no rounding).
- **Approval comments** reuse a simple comment thread on the week, visible to the author, the approver(s) and workspace admins.
- **Reports attribute time** to the project the entry was logged in; "client" grouping uses the project's Client name; projects without one are grouped as "No client".
- **"Contractor"** for payout exports means any person with a cost rate on the rate card in that period; Plane does not track employment type.
- **Export delivery** follows the existing export pattern (background job, emailed time-limited link), with the link restricted to billing managers and workspace admins.
- **Existing behaviour reused**: authentication, workspace/project roles, project leads, `is_time_tracking_enabled`, notification and email infrastructure, and the existing public-address check for outbound URLs (extended to cover redirects).
- **Out of scope** (PRD non-goals): invoicing, payments, tax, employee payroll, automatic activity capture, estimates rework, writing to calendars.
