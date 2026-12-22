# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Time Tracking — Worklogs, Timesheets & Billable Reports (PRD rev 5, 2026-12-04, Jira epic WM-1820). Worklogs on work items (timer, manual entries, Time tab), a weekly workspace-level timesheet, calendar-feed suggestions, submit & approve with locking, a workspace rate card, utilization/profitability reports with shared results, and monthly billing and contractor-payout exports built from approved time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project with time tracking turned on. They either start a timer from the work-item header and stop it when done, or click **Log time** in the work item's **Time** tab and type a duration (`1h 30m`, `1.5`, `90m`) and a date. The entry appears in the Time tab with their avatar, date, duration, description and billable flag. The Time tab also shows a totals bar: logged time, the estimate (if the project uses time estimates) and the time remaining. Today's "Worklog" empty state is replaced by this tab.

**Why this priority**: Logging time against the work item is the base of the feature. Timesheets, approvals, reports and exports all build on time entries. On its own it already removes the "copy the work-item ID into Toggl" step.

**Independent Test**: Turn on time tracking for a project, then log time on a work item with the timer and manually. Check the entries and totals in the Time tab and that the project setting is enforced.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a project member viewing a work item, **When** they start the timer, wait, then stop it, **Then** a form opens with the elapsed duration (editable), a description field and a Billable toggle defaulting to the project's "Billable by default" setting. Saving creates an entry with source `timer`.
2. **Given** a running timer on work item A, **When** the same person starts a timer on work item B (in any tab, browser or device), **Then** the timer on A stops, its time is saved as an entry on A, and the timer on B starts.
3. **Given** a running timer, **When** the person reloads the page or opens Plane on another device, **Then** the workspace header still shows the running timer ("⏱ KF-142 · 00:14:32") with time counted from when it started.
4. **Given** a project with time tracking off, **When** anyone tries to log time on one of its work items through any channel, **Then** the request is refused with the error code `time_tracking_disabled` and no entry is created.
5. **Given** a closed or archived work item in a project with time tracking on, **When** a project member logs time on it, **Then** the entry is accepted.
6. **Given** a project guest, **When** they log time on a work item they can open, **Then** the entry is created for themselves. If they try to log time for another person, the request is refused.
7. **Given** a project admin, **When** they log or edit time for another member of that project, **Then** the entry is recorded for that member, and the activity shows who actually created or changed it.
8. **Given** a duration of 0 minutes, more than 1,440 minutes, or a description over 2,000 characters, **When** the person saves, **Then** the entry is rejected with a message saying which field is invalid.
9. **Given** any user who can open the work item, **When** they open the Time tab, **Then** they see its entries and the hour totals. Money amounts (bill rate × duration) appear only for billing managers and workspace admins (see FR-052).

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens **Time → My timesheet**, which shows the current week by default (Mon–Sun columns, one row per work item, hours in the cells), across all the projects they log time in. They add rows by searching their recent work items or by pasting a work-item link, an identifier (`KF-142`) or a work-item UUID. Each row shows the work item's identifier, title, state, priority and project. Typing hours in a cell creates or updates their single "timesheet" entry for that work item and day. Timer and manual entries from Story 1 add up in the same cells.

**Why this priority**: Goal 2 of the PRD is one timesheet per person per week. Most people log time this way, and approval needs the timesheet before it can work.

**Independent Test**: Open the timesheet for a week, add rows by search, by link, by identifier and by UUID, then fill in cells. Check that entries are created, updated and cleared, and that rows with no hours are kept.

**Acceptance Scenarios**:

1. **Given** a person opening a week for the first time, **When** the timesheet loads, **Then** one timesheet exists for that person and that ISO week (Monday start, in the person's timezone), in status `draft`.
2. **Given** the Add row field, **When** the person pastes `https://<host>/<workspace>/browse/KF-142/`, `KF-142` or the work item's UUID for a work item they can open, **Then** the row is added and shows identifier, title, state, priority and project.
3. **Given** a link, identifier or UUID for a work item the person cannot open (a project they're not in, a project where guests can't see that item, another workspace, or an item that doesn't exist), **When** they paste it, **Then** they get the same generic "work item not found or not accessible" response in every case, with no details about the work item.
4. **Given** a row with no hours, **When** the person reloads the week later, **Then** the row is still there.
5. **Given** a cell with an existing "timesheet" entry, **When** the person changes the value, **Then** that entry is updated. **When** they clear it to empty or 0, **Then** that entry is deleted. Timer, manual and calendar entries for the same cell are not changed by cell edits.
6. **Given** a row for a work item whose project has time tracking turned off, **When** the person types hours in its cells, **Then** the cell is refused with `time_tracking_disabled`.
7. **Given** a week with zero hours, **When** the person submits it, **Then** the submission is accepted (holidays).

---

### User Story 3 - Submit a week and have it approved (Priority: P1)

The person clicks **Submit week**. Before submitting, the timesheet shows who it will go to ("Goes to: Ana Ruiz"). The approver gets an in-app notification and an email. They open **Time → Approvals** and see one card per submitted week: person, total hours, billable hours and entries grouped by project. They can comment, **Reject** with a reason (week goes back to `draft`) or **Approve**. They can also select several weeks and approve them all at once. The author can keep correcting a submitted week until it is approved. Once approved, the week and its entries are locked. Only a workspace admin can reopen it.

**Why this priority**: Goal 3 says approved weeks are the single source of truth for billing and payouts. Exports have no valid input without approval.

**Independent Test**: Submit weeks with different project mixes and check who the approver is. Approve, reject, bulk-approve and reopen as the right and the wrong users. Check that locking holds for every way of writing an entry.

**Acceptance Scenarios**:

1. **Given** a draft week where most minutes are in project P whose lead is L (L is not the submitter), **When** the person submits, **Then** the week becomes `submitted`, L is stored as the approver, and L is notified in-app and by email.
2. **Given** two projects tied on minutes, **When** the week is submitted, **Then** the main project is the one with the most recent entry.
3. **Given** the main project has no lead, **When** the week is submitted, **Then** the approver is the workspace's Default approver. If no Default approver is set, the week shows in Approvals for every workspace admin.
4. **Given** the submitter is the lead of their main project, or is the workspace's Default approver, **When** they submit, **Then** they are never stored as their own approver. The week goes to the next eligible approver: the Default approver if that's someone else, otherwise all workspace admins (FR-033).
5. **Given** a submitted week, **When** the author edits, adds or deletes entries, **Then** the changes are saved, recorded in the week's activity, and the week stays `submitted`.
6. **Given** an approver who opened a week's card, **When** the author changes the week afterwards and the approver then clicks Approve, **Then** the approval is refused with a "this week changed since you opened it" message and the card refreshes. Approval always applies to the content the approver last saw (FR-036).
7. **Given** a submitted week, **When** its approver or a workspace admin approves it, **Then** the week and every entry in it become `approved`, and the approver and the time are recorded.
8. **Given** a user who is neither the week's approver nor a workspace admin, **When** they try to approve, reject or view that week's approval card, **Then** they are refused.
9. **Given** a reject with no reason, **When** submitted, **Then** it is refused. With a reason, the week returns to `draft`, the author is notified with the reason, and a later re-submission works out the approver again.
10. **Given** an approved week, **When** anyone tries to change any of its entries in any way (grid, Time tab, entry edit/delete, stopping a timer into that week, converting a calendar suggestion, public API, project admin acting for someone), **Then** the change is refused.
11. **Given** an approved week, **When** a workspace admin reopens it, **Then** it returns to `submitted`, unless any of its entries are in an export that has been marked as sent, in which case reopening is refused.
12. **Given** a work item with approved time, **When** someone tries to delete the work item, **Then** deletion is refused with a message pointing to the approved time.
13. **Given** five selected weeks, one of which changed since it was loaded, **When** the approver clicks Approve selected, **Then** the four unchanged weeks are approved and the changed one is reported back for review.

---

### User Story 4 - Maintain the rate card and keep rates private (Priority: P2)

A billing manager (a new per-member flag that workspace admins turn on in Settings → Members) or a workspace admin opens **Settings → Billing rates**. They set a default bill rate and cost rate per person, optional bill-rate overrides per project, and an effective-from date for each rate. Entries are valued at the rate in effect on their date. No one else can see rates or any amount calculated from them.

**Why this priority**: Value, cost, margin and exports all need rates. Rate privacy (Goal 4) must be in place before any money figure appears anywhere.

**Independent Test**: Enter rates with different effective dates and project overrides. Check that entries are valued with the right rate. Check that regular members, guests and project leads can't see rates or any money amount through any screen, report, notification or API response.

**Acceptance Scenarios**:

1. **Given** a person with a rate effective 2027-01-01 and a new rate effective 2027-02-01, **When** entries dated 2027-01-31 and 2027-02-01 are valued, **Then** each uses the rate in effect on its own date.
2. **Given** a project bill-rate override for a person, **When** their entries in that project are valued, **Then** the override is used for bill value. Cost uses the person's cost rate.
3. **Given** a workspace member who is not a billing manager or workspace admin (including project admins, project leads and guests), **When** they open the rate card or request rates, **Then** access is refused.
4. **Given** the same member, **When** they view a work item's Time tab, the timesheet, an approval card, a report or any notification, **Then** no money amount based on rates (value, cost, margin, rate) is shown or returned.
5. **Given** a workspace admin, **When** they turn on the billing manager flag for a member, **Then** that member gets rate card, cost/margin and export access. Turning it off removes that access straight away.

---

### User Story 5 - Run reports (Priority: P2)

Leads and finance open **Time → Reports**. There are three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports: a date range, a group-by (project / person / client / week / label) and filters (project, person, billable, approval status). Every viewer sees Hours, Billable hours and Approved hours. Billing managers and workspace admins also see Value, Cost and Margin. Reports can be saved with a name, are listed for the whole workspace, and can be shared by link.

**Why this priority**: Reports answer "where did our time go" (Goal 5) and are needed for Halcyon's Monday review. They depend on entries (P1) and, for money columns, on rates (P2).

**Independent Test**: Seed entries across projects and people. Run built-in and custom reports as a regular member, a guest, a billing manager and an admin. Check row scope, columns, consistency between viewers who share an access scope, and response time at the target data size.

**Acceptance Scenarios**:

1. **Given** a regular member, **When** they run any report, **Then** only projects they are a member of appear, and the totals include only those projects.
2. **Given** a workspace admin or billing manager, **When** they run the same report, **Then** all projects appear, along with the Value, Cost and Margin columns.
3. **Given** a saved report opened by a billing manager first and then by a regular member within the result-reuse window, **When** the member opens it, **Then** they never see projects outside their scope, or Value/Cost/Margin, from the billing manager's result.
4. **Given** sixty viewers with the same access scope opening the same saved report within a few minutes, **When** they compare figures, **Then** they all see identical numbers along with the time the numbers were computed.
5. **Given** a saved report, **When** a workspace member opens its shared link, **Then** the report opens with that member's own row and column scope applied. A person outside the workspace can't open it.
6. **Given** a workspace with 2 million time entries, **When** built-in and saved reports are opened, **Then** 95% open within 1.5 seconds.

---

### User Story 6 - Export approved time for billing and contractor payouts (Priority: P2)

A billing manager or workspace admin produces a **Billing export** for a client or project and a month: approved billable entries with date, person, work item, description, hours, bill rate and amount, as plain CSV or Xero-ready CSV. They can also produce a **Payout export** for a month: approved hours per contractor multiplied by their cost rate. When they're done they mark the export as sent.

**Why this priority**: This is the business outcome for agencies like Kestrel (billing clients and paying freelancers). It depends on approval (P1) and rates (P2).

**Independent Test**: Generate both exports for a month that has a mix of approved, submitted and draft weeks. Check that only approved entries are included, amounts use the rates in effect on each entry's date, and only allowed users can run or download exports.

**Acceptance Scenarios**:

1. **Given** a month with approved and unapproved entries, **When** a billing export is generated, **Then** only approved billable entries are included. The data is read at generation time, not from any reused report result.
2. **Given** a payout export for a month, **When** generated, **Then** each contractor's approved hours are multiplied by the cost rate in effect on each entry's date. Different currencies are never added together (see Assumptions).
3. **Given** a regular member, project lead or guest, **When** they request an export or its download link, **Then** they are refused.
4. **Given** an entry description that starts with `=`, `+`, `-`, `@` or a tab/carriage return, **When** it is written to the CSV, **Then** it is neutralized so spreadsheet tools don't treat it as a formula.
5. **Given** an export marked as sent, **When** a workspace admin tries to reopen a week whose entries are in it, **Then** reopening is refused.
6. **Given** a completed export, **When** it is ready, **Then** only the person who requested it gets a download link, the link expires, and the export is recorded with who ran it and when.

---

### User Story 7 - Calendar suggestions (Priority: P3)

A person pastes their calendar's ICS address (Google secret address, Outlook published calendar, iCloud public calendar, Nextcloud/SOGo, or on-prem Exchange OWA publishing) under **My timesheet → Calendar**. Events from the current and previous week show up as grey suggestion chips in the timesheet's day columns. A suggestion is pre-filled with a work item when its title or description contains an identifier the person can open. One click turns it into an entry. The panel shows Last synced, a **Sync now** button, and, when the feed can't be read, a diagnosis of why.

**Why this priority**: Very useful for meeting-heavy teams (Norrland), but optional. Timesheets work without it, and it has the most security exposure (fetching arbitrary URLs from the server).

**Independent Test**: Connect feeds of each supported kind, including one that redirects. Check suggestions, conversion, pausing after repeated failures, disconnecting, and that feeds pointing to or redirecting to internal network addresses are refused.

**Acceptance Scenarios**:

1. **Given** a connected feed, **When** it syncs, **Then** events in the current and previous week become suggestions, excluding all-day events and events marked "free". The same event (by event ID and recurrence instance) is never duplicated on later syncs.
2. **Given** a suggestion whose title contains `KF-142` and a person who can open KF-142, **When** it is shown, **Then** it is pre-filled with KF-142. If the person can't open KF-142, it is not pre-filled and no detail of KF-142 is revealed.
3. **Given** a suggestion, **When** the person clicks it and confirms, **Then** an entry with source `calendar` is created for the event's duration (limited to 1,440 minutes), unless the week is approved.
4. **Given** a saved feed, **When** the person views the calendar panel, **Then** only the feed's host is shown, never the full address.
5. **Given** a feed address, or any redirect along the way, that points to a loopback, link-local, private, or other non-public address and is not on the instance's list of approved internal calendar servers, **When** a sync runs, **Then** the fetch is refused before connecting to that address, and the panel shows a generic "address not allowed" reason with no response content.
6. **Given** a feed on a public host that returns an error page, **When** sync fails, **Then** the panel shows the HTTP status and up to the first 2 KB of the response text so the person can tell an expired link from a login page.
7. **Given** Sync now was used less than a minute ago, **When** the person clicks it again, **Then** no new fetch happens and the panel says when the next sync is allowed.
8. **Given** 10 failures in a row, **When** the tenth fails, **Then** the feed is paused and the person is notified. Saving the feed again or clicking Sync now resumes it.
9. **Given** a connected feed, **When** the person disconnects it, **Then** the stored address and all unconverted suggestions are deleted. Entries already created from suggestions are kept.
10. **Given** a workspace with calendar suggestions turned off, **When** a person opens the calendar panel, **Then** they cannot connect a feed and no syncs run for that workspace.

---

### User Story 8 - Configure time tracking for the workspace and projects (Priority: P3)

Workspace admins open **Workspace settings → Time tracking** to set the Default approver, the rounding increment (1, 5, 6 or 15 minutes), and whether calendar suggestions are on. They grant the billing manager flag per member. Project admins use **Project settings → Features**, which already has the Time tracking toggle, to set **Client name** and **Billable by default**. On self-managed instances, the instance administrator maintains the list of internal calendar servers that feeds may be fetched from.

**Why this priority**: Defaults work out of the box, so these settings fine-tune the earlier stories rather than make them possible.

**Independent Test**: Change each setting and check its effect, and check that only the allowed roles can change it.

**Acceptance Scenarios**:

1. **Given** rounding set to 15 minutes, **When** a person logs 7 minutes, **Then** the stored duration is rounded up to the next multiple of 15 (15 minutes) and the person sees the rounded value before saving.
2. **Given** a project with Billable by default off, **When** a new entry is created on its work items, **Then** the billable toggle starts off.
3. **Given** a non-admin workspace member, **When** they try to change workspace time-tracking settings or grant the billing manager flag, **Then** they are refused.
4. **Given** the instance-level Time tracking feature flag is off, **When** any user opens Plane, **Then** all time-tracking screens, endpoints and background syncs are unavailable.

---

### Edge Cases

- **Week boundaries and timezones**: An entry's week is worked out from its date in the time owner's timezone. If a person changes timezone, existing entries keep their dates and timesheets.
- **Timer running past midnight or over 24 h**: When stopped, the entry is dated on the start date. If the elapsed time is over 1,440 minutes, the stop form starts at 1,440 and asks the person to check it.
- **Timer stops into an approved week**: If the timer's week was approved while it was running, stopping the timer refuses to save. The person sees the elapsed time and can log it to an open week.
- **Timer on a work item that became inaccessible** (person removed from the project, time tracking turned off, work item deleted): Stopping discards the timer, tells the person, and does not create an entry.
- **Person removed from a project or the workspace**: Their existing entries and timesheets are kept for reporting and export. They can't log new time in that project, and an entry can't be moved onto a work item they can't access.
- **Moving an entry to another work item**: The person must be able to log time on the target work item (project membership, time tracking on, and guest visibility rules). Otherwise the edit is refused the same way as an inaccessible work item.
- **Approver loses eligibility before acting** (left the workspace, demoted, removed as lead): The week stays approvable by workspace admins, and admins see it in their Approvals queue.
- **Concurrent writes during approval**: An entry write and an approval of the same week must never both succeed in a way that leaves an unreviewed change inside an approved week.
- **Project admin enters time for someone whose week is submitted**: Allowed; this counts as a change to that week (see Story 3, scenario 6). Not allowed if the week is approved.
- **Deleted work item with only open (unapproved) time**: Allowed. Its open entries are removed along with the work item and recorded in activity.
- **Calendar event with no end time, or longer than a day**: Not suggested. Recurring events produce one suggestion per occurrence in range.
- **Feed larger than 5 MB or slower than 20 s**: The sync fails with a clear reason (`too_large`, `timeout`) and counts toward pausing.
- **Rates missing for a person on an entry's date**: Value/Cost are shown as "no rate" for those entries in reports. Exports list the entries as missing a rate and do not treat them as zero.
- **Reports with group-by label**: An entry on a work item with several labels counts under each label, and the report says that label totals can add up to more than the overall total.
- **Shared report opened by someone with a different scope**: They see the same definition but their own scope (Story 5, scenario 3). "Same numbers" holds only between viewers with the same scope.

## Requirements *(mandatory)*

### Functional Requirements

**Time entries (worklogs)**

- **FR-001**: Each time entry MUST record the work item, the person whose time it is, a date, a duration in whole minutes from 1 to 1,440, an optional description of up to 2,000 characters, a billable flag, a source (`timer`, `manual`, `timesheet`, `calendar`, `api`), the person who created it and its approval status.
- **FR-002**: The system MUST allow at most one running timer per person per workspace. Starting a timer on another work item MUST stop and save the running one. The timer MUST be kept on the server so it is shown on every device and survives reloads.
- **FR-003**: The system MUST accept time only on work items whose project has time tracking on, and MUST refuse other requests with error code `time_tracking_disabled`. Closed and archived work items MUST accept time.
- **FR-004**: Workspace members and guests MUST be able to log time only for themselves, and only on work items they are allowed to open (project membership, plus guest visibility rules where guests can see only their own work items).
- **FR-005**: Project admins MUST be able to create, edit and delete time for any member of their project, on that project's work items only. Each such change MUST record who made it.
- **FR-006**: The author of an entry, or an admin of the entry's project, MUST be able to edit or delete it until the entry's week is approved. Any change that moves an entry to another work item MUST pass the same checks as creating an entry on that work item.
- **FR-007**: The public API MUST expose time entries (list, create, edit, delete) under exactly the same validation, access and locking rules as the app, with source `api` for created entries.
- **FR-008**: Entry durations MUST be rounded up to the workspace rounding increment (1, 5, 6 or 15 minutes; default 1) when saved, and the rounded value MUST be shown to the person before saving.
- **FR-009**: The work item's Time tab MUST show its entries newest first (avatar, date, duration, description, billable flag) and a totals bar (logged, estimate if the project uses time estimates, remaining) to everyone who can open the work item.

**Timesheets**

- **FR-010**: The system MUST keep exactly one timesheet per person per workspace per ISO week (Monday start, in the person's timezone). It MUST be created automatically on the first entry in that week or the first time the person opens it.
- **FR-011**: The timesheet grid MUST list every work item the person logged time on that week plus rows they added. Each row MUST show identifier, title, state, priority and project.
- **FR-012**: Adding a row MUST accept a work-item link, an identifier (`PROJ-123`) or a work-item UUID. All three MUST be resolved by the server with the same rules everywhere (grid, API, week CSV import).
- **FR-013**: Row resolution MUST return a work item only if the requester can open it in that workspace. All failures (not found, other workspace, not a project member, hidden from guests) MUST return the same generic response with no details about the work item.
- **FR-014**: The Add row search MUST offer the person's recent work items (assigned, created, commented on or logged time on in the last 30 days) and only those they can currently open.
- **FR-015**: Rows MUST persist for the week even with no hours. Removing a row that has entries MUST require the entries to be cleared first (or removed in the same confirmed action) and MUST NOT be possible in an approved week.
- **FR-016**: Typing in a cell MUST create, update or delete (when empty or 0) only the person's single `timesheet`-source entry for that work item and day. Cells MUST show the total of all sources for that work item and day.
- **FR-017**: People MUST be able to see and edit only their own timesheet in the grid. Project admins act on others' time through entries (FR-005), not through others' timesheets.
- **FR-018**: Submitting MUST be allowed with zero hours.
- **FR-019**: Importing a week from CSV MUST resolve work items as in FR-012/FR-013 and MUST report each rejected line with its reason without creating partial entries for that line.

**Approval**

- **FR-020**: A timesheet MUST have status `draft`, `submitted` or `approved`. Submit moves `draft` → `submitted`. Reject moves `submitted` → `draft`. Approve moves `submitted` → `approved`. Reopen moves `approved` → `submitted`.
- **FR-021**: At submission the system MUST work out and store one approver: the lead of the project where the person logged the most minutes that week (ties go to the project of the most recent entry), otherwise the workspace Default approver, otherwise all workspace admins as a group. It MUST work this out again on every re-submission after a rejection.
- **FR-022**: The timesheet MUST show who it will go to before submission, using the same rule as FR-021.
- **FR-023**: Submitting MUST notify the approver (or each workspace admin when routed to admins) in-app and by email. Reject MUST notify the author with the reason. Approve MUST notify the author. Notifications MUST NOT contain rates or amounts.
- **FR-024**: Only the week's stored approver and workspace admins MUST be able to view a submitted week's approval card, comment on it, approve it or reject it.
- **FR-025**: The Approvals queue MUST list only the weeks routed to the caller (for workspace admins: all submitted weeks). Each card shows person, total hours, billable hours and entries grouped by project.
- **FR-026**: Reject MUST require a non-empty reason.
- **FR-027**: Approve MUST set the week and every entry in it to `approved` and record who approved and when, all at once: either every entry and the week are approved, or none are.
- **FR-028**: Approve selected MUST apply the single-week Approve (with all of its checks) to each selected week separately and report the result for each week.
- **FR-029**: Approved weeks and their entries MUST NOT be editable or deletable through any channel: grid, Time tab, entry edit/delete, timer stop, calendar conversion, public API, CSV import, or project admin action for others.
- **FR-030**: Only workspace admins MUST be able to reopen an approved week, and only while none of its entries are in an export marked as sent.
- **FR-031**: Deleting a work item that has approved time MUST be refused with a message pointing to the approved time.
- **FR-032**: The author MUST be able to edit a submitted week without recalling it. Each change after submission MUST be recorded in the week's activity.
- **FR-033**: The system MUST NOT let anyone approve their own timesheet. If the routing rule (FR-021) would pick the submitter, the next fallback MUST be used: Default approver if it's someone else, otherwise workspace admins other than the submitter. If the submitter is the only workspace admin, they MAY approve their own week, and this MUST be flagged in the week's activity and in the approval record.
- **FR-034**: An approver who is not a member of some of the projects in a week MUST see only project names and hour totals for those projects, not work-item titles or descriptions, and MUST still be able to approve the whole week.
- **FR-035**: Submit, approve, reject and reopen MUST each be recorded as a timesheet activity. Entry create, update and delete MUST be recorded in the work item's activity.
- **FR-036**: Approval MUST apply to the version of the week the approver last loaded. If any entry in the week changed after that, Approve MUST be refused with a "changed since you opened it" response and the latest version. Entry writes and approval MUST be handled so that a write that commits after the version check can never end up inside an approved week.

**Rates**

- **FR-037**: The rate card MUST hold, per person, a default bill rate and an optional cost rate with a currency, plus optional per-project bill-rate overrides. Each has an effective-from date.
- **FR-038**: An entry MUST be valued at the rate (project override if there is one, otherwise default) in effect on the entry's date.
- **FR-039**: Only billing managers and workspace admins MUST be able to view or change the rate card. Each change MUST be recorded with who made it and when.
- **FR-040**: Workspace admins MUST be able to grant and revoke the billing manager flag for any workspace member (any role). Access changes MUST take effect on the member's next request.

**Reports**

- **FR-041**: The system MUST provide three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports defined by date range, group-by (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-042**: Reports MUST include only projects the viewer is a member of, except for workspace admins and billing managers, who see all projects. Filters MUST NOT widen this scope.
- **FR-043**: Every viewer MUST see Hours, Billable hours and Approved hours. Value, Cost and Margin MUST be returned only to billing managers and workspace admins.
- **FR-044**: Saved reports MUST be listed for every workspace member and openable by a shareable link that requires workspace membership. Opening a saved report MUST apply the viewer's own scope (FR-042, FR-043).
- **FR-045**: The system MAY reuse a computed report result for up to 10 minutes. A reused result MUST be shared only between viewers with exactly the same scope (same set of visible projects and same money-column access), MUST NOT outlive revocation of the viewer's access, and MUST show when it was computed.
- **FR-046**: Built-in and saved reports MUST open within 1.5 s at the 95th percentile for workspaces with up to 2 million time entries.
- **FR-047**: Only the creator of a saved report and workspace admins MUST be able to rename, edit or delete it.

**Exports**

- **FR-048**: Billing managers and workspace admins MUST be able to generate a Billing export (approved billable entries for a client or project and a calendar month: date, person, work item, description, hours, bill rate, amount; as plain CSV or Xero-ready CSV) and a Payout export (approved hours per contractor for a month multiplied by their cost rate).
- **FR-049**: Exports MUST include approved entries only and MUST be built from live data at generation time.
- **FR-050**: Each export MUST be recorded with kind, period, scope, who ran it and when. It MUST be downloadable only by billing managers and workspace admins through expiring links, and MUST be able to be marked as sent.
- **FR-051**: Export files MUST neutralize cell values that spreadsheet tools would treat as formulas.

**Rate privacy (applies across all features)**

- **FR-052**: Rates and every amount derived from them (entry value, report Value/Cost/Margin, export amounts) MUST be visible only to billing managers and workspace admins in every screen, response, notification, email and export. For everyone else the Time tab, timesheet, approval cards and reports MUST show hours only.

**Calendar suggestions**

- **FR-053**: Each person MUST be able to connect at most one calendar feed per workspace. The feed address MUST be stored encrypted. After saving it, only its host MUST ever be shown back to anyone.
- **FR-054**: Feeds MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now, limited to one manual sync per person per minute (enforced by the server).
- **FR-055**: Suggestions MUST be generated for events in the current and previous week, excluding all-day and "free" events, and MUST be identified by feed + event ID + recurrence instance so re-syncs update rather than duplicate them.
- **FR-056**: A suggestion MUST be pre-filled with a work item only when the event title or description contains an identifier that resolves (FR-013) to a work item the person can open.
- **FR-057**: Converting a suggestion MUST create an entry with source `calendar` under all entry rules (FR-001–FR-006, FR-029).
- **FR-058**: Feed fetches MUST use only http/https, MUST give up after 20 seconds or 5 MB, and MUST follow at most 5 redirects.
- **FR-059**: Before connecting, every address in the chain (the first one and each redirect target) MUST be checked. The connection MUST be made to the exact address that was checked, so a second DNS lookup can't switch it. Connections to loopback, link-local, private, carrier-grade NAT, multicast, reserved or cloud-metadata addresses MUST be refused unless the host and the resolved address both match the instance's approved internal calendar server list (FR-062).
- **FR-060**: On failure, the panel MUST show the error status and up to the first 2 KB of the response body as plain text (never rendered as HTML). When the failure is a refused address (FR-059), no response content is shown. Failure details MUST be visible only to the feed's owner.
- **FR-061**: After 10 failures in a row, the feed MUST be paused and its owner notified. Disconnecting MUST delete the stored address and all unconverted suggestions.
- **FR-062**: The approved internal calendar server list (hostnames and IP ranges) MUST be an instance-level setting that only the instance administrator can change. On Plane Cloud it MUST be empty and not editable by workspaces.
- **FR-063**: Workspace admins MUST be able to turn calendar suggestions off for the workspace. When off, no feeds can be connected and no syncs run.

**Settings & rollout**

- **FR-064**: Workspace admins MUST be able to set the Default approver (a workspace member), the rounding increment, and the calendar-suggestions toggle.
- **FR-065**: Project admins MUST be able to set the project's Client name (up to 255 characters) and Billable by default (default on), next to the existing Time tracking toggle.
- **FR-066**: An instance-level Time tracking feature flag MUST hide and disable all time-tracking screens, endpoints and background jobs when off.
- **FR-067**: The feature MUST behave the same on Plane Cloud and self-managed instances, except for the instance-level settings above.
- **FR-068**: All user-facing text MUST be translatable and present in every supported locale.

### Key Entities *(include if feature involves data)*

- **Time entry**: One piece of time spent by a person on a work item on a date. It has duration, description, billable flag, source, creator, approval status (`open`/`approved`, following its week), and a link to its timesheet. It belongs to a project and a workspace.
- **Timesheet**: One person's week in one workspace (Monday start). It has status (`draft`/`submitted`/`approved`), submitted-at, stored approver (a person, or "workspace admins"), approved-by/at, reject reason, and a version that changes on every entry change (FR-036).
- **Timesheet row**: A work item pinned to a timesheet, kept even with no hours, with a sort order.
- **Running timer**: The single active timer of a person in a workspace: work item and start time.
- **Calendar feed**: A person's encrypted feed address and its host, last synced time, last status, last response excerpt (≤ 2 KB), consecutive failure count and paused flag.
- **Calendar suggestion**: An event occurrence from a feed (event ID, recurrence instance, start, end, title), with an optional pre-filled work item and, after conversion, the entry it became.
- **Member rate**: A person's bill rate, optional cost rate, currency and effective-from date, optionally for one project (bill-rate override).
- **Billing manager flag**: A per-workspace-member permission granting rate card, money columns and exports.
- **Project time settings**: Existing Time tracking toggle, plus Client name and Billable by default.
- **Workspace time settings**: Default approver, rounding increment, calendar suggestions on/off.
- **Instance time settings**: Time tracking feature flag; approved internal calendar servers.
- **Saved report**: Name, definition (date range, group-by, filters) and creator, visible to the workspace.
- **Export**: Kind (billing/payout), period, scope, file, who ran it, when, and marked-sent time.
- **Timesheet activity**: The history of a week: submit, edits after submission, approve, reject (with reason), reopen, comments.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can log time in under 10 seconds from a work item, the timesheet grid, or a calendar suggestion (median, in usability testing with design partners).
- **SC-002**: 95% of built-in and saved report opens finish within 1.5 seconds for workspaces with up to 2 million time entries, including the Monday-morning peak of ~60 people opening the same report within a few minutes.
- **SC-003**: Median time from submit to approve is under 24 hours in design-partner workspaces during beta.
- **SC-004**: 100% of entries in billing and payout exports belong to approved weeks, and 0 entries in approved weeks change after approval without a recorded reopen (checked by audit of the beta period).
- **SC-005**: In permission testing, 0 cases where a user who is not a billing manager or workspace admin can see a rate, value, cost, margin or export amount through any screen, response, notification or export.
- **SC-006**: In permission testing, 0 cases where pasting a link, identifier or UUID, using a calendar suggestion, opening a shared report, or opening an approval card reveals a work item's details to someone who can't open that work item.
- **SC-007**: In security testing, 0 calendar-feed fetches reach a non-public address (directly, by redirect, or by DNS rebinding) unless it is on the instance's approved internal server list.
- **SC-008**: 0 weeks approved by their own submitter, except where the submitter is the workspace's only admin, and those are flagged.
- **SC-009**: In the beta, at least 60% of time-tracking-enabled design-partner projects have at least one entry per week, and at least 70% of submitted weeks are approved without being rejected.
- **SC-010**: Support tickets about connecting an external time tracker to Plane drop by 50% within two quarters of GA.
- **SC-011**: In beta, at least 80% of calendar feed failures can be diagnosed by the user from the panel without filing a support ticket (measured by tickets per failing feed).

## Assumptions

Decisions made without stakeholder input. Each one resolves an ambiguity or a conflict in the PRD.

- **Rate privacy wins over the Time tab "value" column (PRD §5.1 vs Goal 4)**: Entry value is duration × the person's bill rate. Showing it to "everyone who can open the work item" (including client guests and contractors) would reveal each person's bill rate (value ÷ duration). Goal 4 says anything that reveals rates is restricted. So value, and the report **Value** column (PRD §5.5 lists it for everyone; per-person grouping reveals bill rates the same way), are shown only to billing managers and workspace admins. Other viewers see hours. Kestrel's "what is this costing the client" need is met for their finance/billing managers. A per-project "show value to leads" option can be considered for v1.1.
- **Report result reuse is per access scope (PRD §7.5 vs FR-21)**: The PRD's cache keyed only by report or definition would serve one viewer's result (including all-project rows and Cost/Margin) to everyone. Reuse is therefore limited to viewers with the same scope. "Everyone sees the same numbers" holds within a scope, which is the Monday-review case (leads with the same project scope). The 10-minute staleness window is kept.
- **Approvers can't approve their own week (PRD §7.4 gap)**: With leads often being contractors (9 of 14 at Kestrel) and any member able to create a project and set a lead, the "most minutes" rule would let a person route their own week (and their payout) to themselves. The rule skips the submitter (FR-033). If the submitter is the workspace's only admin, self-approval is allowed but flagged, so small workspaces aren't blocked.
- **Approval applies to what the approver saw (PRD §5.4 + §7.4)**: Because submitted weeks stay editable and the Approvals page loads once, an author could otherwise change entries between review and approval. Approval is tied to the week's version (FR-036). This keeps "no recall to fix a typo" and doesn't let unseen changes be approved.
- **Approvers outside some of the week's projects** see project names and hour totals for those projects only (FR-034), so routing to one approver doesn't leak work-item details across projects.
- **Internal calendar server list is an instance setting, not a workspace setting (PRD §10)**: The internal network belongs to whoever runs the Plane instance. On Cloud, letting workspace admins allow private addresses would let any customer reach Plane's own internal network and cloud metadata. Self-managed operators (Norrland) maintain the list in instance administration. On Cloud the list is empty. Kestrel's private Nextcloud is not reachable from Cloud anyway, so they need a publicly reachable publishing URL.
- **Every redirect hop is checked**: The PRD checks the feed host before fetching but follows up to 5 redirects. Each hop is checked and connected to by its checked address (FR-059), as Plane's existing link-preview fetching already does. Response excerpts are never shown for refused addresses and are shown as plain text only.
- **Row resolution and suggestions respect access**: The PRD lets any workspace member resolve any link/identifier/UUID to identifier, title, state, priority and project. Resolution is limited to work items the person can open, and every failure gives the same generic response (FR-013), so guests and members can't list or probe projects they're not in.
- **Rounding** rounds up to the next increment (common in billing tools). Default increment is 1 minute (no rounding).
- **Multi-currency payouts (PRD open question 3)**: One payout export file per currency. Amounts in different currencies are never added together.
- **Timer across devices (open question 1)**: The timer lives on the server. The most recent start wins (FR-002). Stopping from any device stops the single timer.
- **Non-billable reason picklist (open question 2)**: Out of scope for v1.
- **Week start (open question 4)**: Monday only in v1.
- **Logged time on cycle/module charts (open question 5)**: Out of scope for v1.
- **Week CSV import** (named in PRD FR-8) is in scope only for importing a person's own week in the Harvest-style columns (date, work item, hours, description, billable). It uses the same resolution and entry rules.
- **"Contractor" for payouts** means any member who has a cost rate in the payout month. No separate contractor flag is added.
- **Timezone**: Uses the person's profile timezone. If none is set, uses the workspace timezone.
- **Approval comments** are stored in the week's activity and visible to the author, the approver and workspace admins.
- **Export downloads** use expiring links (default 7 days, matching existing export behaviour). The email with the link goes only to the requester.
- **Existing building blocks are reused**: the project `is_time_tracking_enabled` flag, project leads, workspace/project roles and guest visibility rules, in-app/email notifications, background job infrastructure, existing export delivery, and the existing server-side safe-fetch for external URLs.
- **Out of scope** (PRD non-goals): invoicing, payments, tax, employee payroll, automatic activity capture, estimates rework, writing to calendars.
