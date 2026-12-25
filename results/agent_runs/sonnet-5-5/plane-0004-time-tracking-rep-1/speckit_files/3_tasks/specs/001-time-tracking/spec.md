# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (Jira epic WM-1820, doc rev 5): worklogs on work items with a timer and a Time tab, a weekly workspace timesheet, calendar suggestions from ICS feeds, submit and approve with locking, a private rate card, reports with a shared result cache, and billing and payout exports."

## Overview

Every project already has a time-tracking switch, but nothing sits behind it. Teams that bill clients, pay contractors by the hour or want to know where a sprint went keep a second tool and copy work-item IDs into it by hand. This feature makes Plane the place where time is logged, reviewed and turned into numbers that finance can use.

Two principles drive the decisions below, and where the source PRD contradicts itself they win:

1. **Approved weeks are the single source of truth.** Nothing reaches a billing or payout export unless it was approved, and what was approved is exactly what the approver reviewed.
2. **Rates are private.** Bill rates, cost rates and anything from which they can be worked out (values, amounts, cost, margin) are visible only to billing managers and workspace admins. Everyone else works in hours.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project with time tracking on. They start a timer from the work-item header, or click **Log time** in the Time tab and type a duration (`1h 30m`, `1.5`, `90m`) and a date. Stopping the timer opens a small form with an editable duration, a description and a Billable toggle (defaulting to the project's setting). The Time tab shows the totals bar (logged, estimate, remaining) and the entries, newest first.

**Why this priority**: Every other part of the feature (timesheets, approval, reports, exports) consumes these entries. It is also the first milestone and delivers value alone.

**Independent Test**: Enable time tracking on a project, log one manual entry and one timer entry on a work item, and confirm both appear in the Time tab with correct totals.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on, **When** a member starts the timer on a work item and stops it later, **Then** a timer entry is saved with the confirmed duration, description and billable flag, and a running timer indicator (identifier plus elapsed time) is shown in the workspace header while it runs.
2. **Given** a running timer on work item A, **When** the member starts a timer on work item B, **Then** the timer on A is stopped and saved as an entry, and B's timer is the only running one.
3. **Given** a project with time tracking off, **When** anyone tries to log time on its work items by any route, **Then** the request is refused with the code `time_tracking_disabled`.
4. **Given** an archived or closed work item in a tracked project, **When** a member logs time, **Then** it is accepted.
5. **Given** a member who is not a project admin, **When** they try to log time as another person, **Then** it is refused; **Given** a project admin, **When** they log or edit time for a member of their own project, **Then** it is accepted.
6. **Given** a viewer who is not a billing manager or workspace admin, **When** they open the Time tab, **Then** each entry shows avatar, date, duration, description and billable toggle but no value or rate-derived amount; **Given** a billing manager or workspace admin, **Then** each row also shows its value (duration × that person's bill rate).
7. **Given** a duration outside 1–1,440 minutes, a description over 2,000 characters, or an unparseable duration text, **When** it is submitted, **Then** it is rejected with a clear message and nothing is saved.
8. **Given** the same person has a timer running in another browser or device, **When** they open any work item, **Then** they see the same running timer and can stop it there.

---

### User Story 2 - Fill in and submit the weekly timesheet (Priority: P1)

**Time** in the workspace sidebar opens **My timesheet** for the current week (Monday–Sunday in the person's timezone): rows are work items, columns are days, cells are hours. The person adds rows by searching recent work items or pasting a work-item link, identifier or UUID, types hours into cells, and presses **Submit week**. The screen shows who the week will go to ("Goes to: Ana Ruiz") before submission.

**Why this priority**: It is the second milestone, the unit that approval and billing operate on, and the main way people log time.

**Independent Test**: Open the current week, paste a work-item link, type hours into two days, submit, and confirm the week shows as submitted with the expected approver.

**Acceptance Scenarios**:

1. **Given** the current week, **When** the person opens My timesheet for the first time, **Then** a draft timesheet exists for them, lists every work item they logged time on that week plus rows they added, and keeps added rows even with zero hours.
2. **Given** a pasted link such as `https://<host>/<workspace>/browse/KF-142/`, the identifier `KF-142`, or the work item's UUID, **When** the person adds it, **Then** the same row (identifier, title, state, priority, project) is returned regardless of which form was used.
3. **Given** a pasted reference to a work item in a project the person is not a member of (or that does not exist, or belongs to another workspace), **When** they add it, **Then** the answer is the same generic "work item not found" outcome and no title, state or other detail is revealed.
4. **Given** a row, **When** the person types hours in a day cell, **Then** the single timesheet-sourced entry for that work item and day is created or updated; timer and manual entries for the same item and day are included in the cell total, and a cell edit never silently rewrites them.
5. **Given** a week with no hours (holiday), **When** the person submits, **Then** it is accepted.
6. **Given** a search term, **When** the person searches for rows, **Then** results are limited to work items the person can access that they were assigned, created, commented on or logged time on in the last 30 days.
7. **Given** a timesheet in any state, **When** another person tries to read or change it through the timesheet screens or API, **Then** it is refused.

---

### User Story 3 - Approve weeks and lock them (Priority: P1)

On submission the week is routed to one approver and that person is notified in-app and by email. The author may keep correcting the submitted week; edits show in the week's activity. The approver opens **Time → Approvals**, sees one card per week (person, total hours, billable hours, entries grouped by project), can comment, **Reject** with a reason (back to draft) or **Approve**, and can approve several weeks at once. An approved week and all its entries are locked.

**Why this priority**: "Approved weeks are the single source of truth" is the feature's central promise, and design partners (agencies, a freight operator) depend on this flow.

**Independent Test**: Submit a week, approve it as the routed approver, then confirm the author can no longer edit or delete any of its entries.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** it is submitted, **Then** the approver is chosen as: the lead of the project with the most minutes that week (tie: the project of the most recent entry); if that project has no lead, the workspace's default approver; if none is set, every workspace admin sees the week. The chosen approver is stored on the week.
2. **Given** the person is themselves the lead of that main project (or is the default approver), **When** they submit, **Then** the week is never routed to them; it goes to the default approver, otherwise to workspace admins, and a person cannot approve their own week even if they are an admin unless no one else can (see Edge Cases).
3. **Given** a submitted week, **When** the author edits, adds or deletes entries, **Then** the edits are saved and recorded in the week's activity, and the approver sees the change flagged on the card.
4. **Given** an approver opened a card, **When** the week was changed by its author after the card was loaded, **Then** approving is refused with a message that the week changed, and the card refreshes so the approver reviews the current content. An approval always covers exactly the content the approver saw.
5. **Given** a submitted week, **When** the approver or a workspace admin approves it, **Then** the week and every entry in it become approved, with who and when recorded, and the author is notified.
6. **Given** a submitted week, **When** it is rejected without a reason, **Then** the rejection is refused; **When** rejected with a reason, **Then** the week returns to draft, the author is notified with the reason, and the approver is recomputed at the next submission.
7. **Given** an approved week, **When** anyone (author, project admin, API client, timer stop, calendar conversion) tries to create, edit, move or delete an entry in that week, **Then** it is refused. This holds even when the attempt races with the approval itself: no entry can be written into a week that is approved or being approved.
8. **Given** an approver who is not a member of every project in the week, **When** they view the card, **Then** for projects they cannot access they see only the project name and hours, not work-item titles or descriptions.
9. **Given** a user who is not the week's approver and not a workspace admin, **When** they try to approve or reject, **Then** it is refused.
10. **Given** a work item with approved time, **When** someone tries to delete it, **Then** deletion is refused with a message pointing to the time.
11. **Given** several weeks selected in Approvals, **When** the approver chooses **Approve selected**, **Then** each week is approved independently; weeks that changed or are no longer approvable are reported as skipped without blocking the rest.

---

### User Story 4 - Rate card and private rates (Priority: P2)

A billing manager or workspace admin maintains a rate card: per person a default bill rate and cost rate, plus optional per-project bill-rate overrides, each with an effective-from date and currency. Entries use the rate effective on their date. Workspace admins grant the billing-manager flag to any member or guest in Settings → Members.

**Why this priority**: Needed for value, cost, margin and exports; a blocker for finance-facing outcomes but not for logging.

**Independent Test**: Set two rates with different effective dates for one person, log entries before and after the change date, and confirm the values use the matching rates only for a billing manager.

**Acceptance Scenarios**:

1. **Given** a rate effective from a date, **When** entries on either side of that date are valued, **Then** each uses the rate effective on its own date; a project override beats the person default for that project.
2. **Given** an ordinary member, guest, project admin or project lead, **When** they try to read or edit the rate card, **Then** it is refused.
3. **Given** a person with no applicable bill rate, **When** their entries are valued, **Then** value is zero and the entry is flagged "no rate" for billing managers rather than silently priced at zero.
4. **Given** a rate card change, **When** an export has already been generated, **Then** that export's figures do not change; only later exports use the new rates.
5. **Given** negative or non-numeric rates, **When** saved, **Then** they are rejected.
6. **Given** any non-privileged viewer, **When** they use any screen, export file, notification or API response, **Then** no rate, value, amount, cost or margin appears, including indirect forms (for example a value column from which a rate can be divided out).

---

### User Story 5 - Reports with shared, fast results (Priority: P2)

**Time → Reports** offers three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports: date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status). Columns are Hours, Billable hours and Approved hours for everyone; Value, Cost and Margin only for billing managers and workspace admins. Reports can be saved (visible in the sidebar to everyone allowed to open reports) and shared by link.

**Why this priority**: Answers "where did our time go" and "are we making money"; valuable once enough time is logged.

**Independent Test**: Run a custom report as a member and as a billing manager over the same data and confirm each sees only their permitted rows and columns.

**Acceptance Scenarios**:

1. **Given** an ordinary member, **When** they run a report, **Then** rows cover only projects they belong to and no Value, Cost, Margin or other rate-derived column is returned.
2. **Given** a billing manager or workspace admin, **When** they run a report, **Then** all projects are included and Value, Cost and Margin are shown.
3. **Given** a shared saved-report link, **When** two people with the same access open it, **Then** they see identical figures; people with different access always see only what their own access allows, never a result prepared for someone with broader access.
4. **Given** a report was computed within the last 10 minutes for a given audience and definition, **When** others in that audience open it, **Then** the result is reused and the page shows when the figures were computed, with a way to refresh.
5. **Given** a workspace with up to 2 million entries, **When** a built-in or saved report is opened, **Then** it displays within 1.5 seconds for 95% of opens.
6. **Given** a label grouping where one work item has several labels, **When** the report is shown, **Then** the label breakdown states that totals can exceed the overall total, and unlabeled work is a visible group.
7. **Given** a workspace guest, **When** they try to open reports, **Then** they are refused (see Assumptions).

---

### User Story 6 - Billing and payout exports (Priority: P2)

Billing managers and workspace admins run a **Billing export** (approved billable entries for a client or project and a month: date, person, work item, description, hours, bill rate, amount; plain CSV or Xero-ready CSV) and a **Payout export** (approved hours per contractor for a month × their cost rate, one file per currency). Files are delivered by emailed download link, recorded with who ran them, and can be marked as sent.

**Why this priority**: The main finance outcome, depending on approval, rates and entries.

**Independent Test**: Approve a week, run a billing export for its month, and confirm only approved billable entries appear with correct rates and amounts.

**Acceptance Scenarios**:

1. **Given** a mix of open, submitted and approved entries, **When** an export runs, **Then** only approved entries are included, read from live data at generation time.
2. **Given** a billing export scoped to a client name or project and a month, **Then** only that scope's approved billable entries appear, with date, person, work item, description, hours, bill rate and amount.
3. **Given** people with cost rates in more than one currency, **When** a payout export runs, **Then** one file per currency is produced and no file mixes currencies.
4. **Given** an export, **When** it is marked as sent, **Then** its marked time is recorded and the weeks it covers can no longer be reopened.
5. **Given** a billing export is for a month, **When** an entry's date falls in the month, **Then** it is included in exactly one monthly export (no double counting across exports already marked as sent).
6. **Given** a non-privileged user, **When** they try to create, list or download an export, **Then** it is refused, and download links work only for the privileged user who generated them or other privileged users.
7. **Given** text fields in the file that start with `=`, `+`, `-` or `@` (descriptions, titles), **When** the file is written, **Then** they are neutralised so opening the file in a spreadsheet cannot run formulas.

---

### User Story 7 - Calendar suggestions (Priority: P3)

In My timesheet → Calendar a person pastes a calendar feed address. Events for the current and previous week appear as grey suggestions in the day columns; one click turns a suggestion into an entry. Events whose title or description holds a work-item identifier are pre-filled with that item. The panel shows last sync, a **Sync now** button, and, on failure, the HTTP status and the first 2 KB of the response. Disconnecting deletes the feed address and unconverted suggestions.

**Why this priority**: A strong adoption lever (meetings are half the day for some partners) but optional for the core loop.

**Independent Test**: Connect a feed containing two events, convert one, and confirm one entry exists and one suggestion remains; then point at an unreadable feed and confirm status and excerpt are shown.

**Acceptance Scenarios**:

1. **Given** a valid feed (including feeds that redirect up to 5 times, and a feed on a customer-network server listed by the admin), **When** it syncs, **Then** events of the current and previous week appear as suggestions, excluding all-day events and events marked free, and a recurring event yields one suggestion per occurrence.
2. **Given** an event title like "KF-142 planning", **When** suggestions are created, **Then** it is pre-filled with that work item only if the person can access it; otherwise the person picks one.
3. **Given** a feed that fails, **When** the panel is shown, **Then** it shows the HTTP status or error name and the first 2 KB of the response, displayed as inert text.
4. **Given** the stored feed address, **When** the panel or any API returns it, **Then** only the host is shown, never the full address (it can contain a secret token), and the full address never appears in logs, errors or notifications.
5. **Given** a feed address pointing at a private, loopback, link-local or cloud-metadata address, or redirecting to one at any hop, or whose name resolves to one when fetched, **When** it syncs, **Then** the fetch is blocked, except that a host or address range the workspace admin explicitly listed under "Calendar servers on your network" may be fetched directly. Link-local and cloud-metadata addresses are never allowed, even if listed.
6. **Given** a blocked or failed fetch to a destination that is not allowed, **When** the panel shows the failure, **Then** it shows the error name only, with no response body from the blocked destination.
7. **Given** 10 consecutive failures, **When** the 10th occurs, **Then** the feed is paused, the person is notified, and **Sync now** or reconnecting resumes it.
8. **Given** Sync now is used again within one minute, **Then** it is refused with a message saying when it can be retried.
9. **Given** an admin turns calendar suggestions off for the workspace, **Then** syncing stops and the Calendar panel is hidden; existing feeds are retained but not read.
10. **Given** a feed over 5 MB or taking over 20 seconds, **Then** the read fails with a clear error name.

---

### User Story 8 - Workspace and project settings (Priority: P3)

Workspace admins configure Time tracking: default approver, rounding (1, 5, 6 or 15 minutes), calendar suggestions on/off, and calendar servers on the network, and grant the billing-manager flag per member. Project admins set Client name and Billable by default next to the existing project toggle. An instance administrator can switch the whole feature on or off.

**Why this priority**: Configuration that makes the other stories fit real organizations.

**Independent Test**: Set rounding to 15 minutes, log 7 minutes, and confirm the stored duration follows the rounding rule.

**Acceptance Scenarios**:

1. **Given** the feature flag is off for the instance or workspace, **When** anyone uses time tracking, **Then** its screens, timer and endpoints are unavailable and existing data is untouched.
2. **Given** a rounding setting, **When** an entry is saved, **Then** its duration is rounded up to the next multiple of the setting (never below 1 minute and never above 1,440), applying to new and edited entries only.
3. **Given** a non-admin, **When** they open or change workspace time-tracking settings, **Then** it is refused; only workspace admins can set the billing-manager flag.
4. **Given** a default approver who is later removed from the workspace, **Then** routing treats the setting as unset.
5. **Given** the project toggle is turned off after entries exist, **Then** existing entries stay visible and reportable and new logging is refused.

---

### Edge Cases

- **Timezone and week boundaries**: A week belongs to the person's timezone; changing timezone never moves existing entries between weeks. A timer crossing midnight is saved to the date it was started, capped at 1,440 minutes; a timer left running for more than 24 hours is stopped at that cap and the person is told.
- **Approved week meets other writers**: A timer stopped, calendar suggestion clicked, or API write targeting a date in an approved week is refused and the timer remains running or the suggestion remains available.
- **Moving an entry to another work item** (the approver's "move 30 min to KF-150" request) requires the same access to the target work item as logging new time there, and is refused if either week involved is approved.
- **Last-admin approval**: if the only possible approver is the author (single-admin workspace), the author may approve their own week and the approval is marked as self-approved in the activity.
- **Approver removed or demoted** after submission: the week is re-routed using the same rule and the new approver is notified.
- **Project lead changed after submission**: the stored approver does not change; a workspace admin can still approve.
- **Person leaves the workspace or project**: their entries and approved weeks are retained; open weeks stay visible to the approver; rates stay on the rate card until removed.
- **Reopen**: a workspace admin can reopen an approved week (back to submitted) only if it is in no export marked as sent; if it is, reopening is refused naming the export. Reopened entries return to editable and the reopen is recorded in the week's activity.
- **Work item moved to another project** or project deleted/archived: approved entries keep their original project for reporting and exports; deleting a project with approved time is refused like work-item deletion.
- **Duplicate pastes**: adding a row already present returns the existing row, not a second one.
- **Calendar event edited or removed** after conversion: the entry is kept unchanged.
- **Same calendar event on two weeks** (recurrence) never merges into one suggestion; the same event synced twice never duplicates.
- **Simultaneous edits** of the same cell from two tabs: the last save wins, and the person sees an "updated elsewhere" notice instead of a silent overwrite of a changed value.
- **Report definition with no matching data** shows empty state, not an error; invalid ranges (end before start, longer than 2 years) are rejected.
- **Currency**: rates and amounts in different currencies are never summed; reports group by currency when needed.
- **Instance with feature flag off then on**: nothing is lost.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: A time entry MUST record a work item, a person, a date, a duration in minutes (1–1,440), an optional description (up to 2,000 characters), a billable flag and a source (timer, manual, timesheet, calendar, api).
- **FR-002**: A person MUST have at most one running timer, visible and stoppable from any browser or device; starting a timer on another work item MUST stop and save the running one.
- **FR-003**: Time MUST be loggable on any work item, including archived and closed ones, whose project has time tracking on; otherwise every route MUST refuse with the code `time_tracking_disabled`.
- **FR-004**: Members and guests MUST be able to log time only as themselves; project admins MAY additionally log or edit time for any member of their own project.
- **FR-005**: A person MUST be able to edit and delete their own entries until the week containing them is approved.
- **FR-006**: An authenticated public API MUST expose creating, listing, editing and deleting time entries with exactly the same permission, validation, locking and privacy rules as the app, acting as the key's owner.
- **FR-007**: The Time tab MUST be shown to everyone who can open the work item and MUST show totals (logged, estimate where the project uses time estimates, remaining) and entries newest first.
- **FR-008**: Duration input MUST accept formats such as `1h 30m`, `1.5` (hours) and `90m`.

**Timesheets**

- **FR-009**: There MUST be one timesheet per person per workspace per week (Monday start, person's timezone), created on first entry or first open.
- **FR-010**: The grid MUST list every work item with time logged that week plus rows the person added; rows MUST persist with no hours.
- **FR-011**: Adding a row MUST accept a work-item link, identifier or UUID, resolved on the server in one shared way for grid, API and any future import, and MUST return identifier, title, state, priority and project only for work items the person is allowed to access; every other case MUST return the same generic not-found result.
- **FR-012**: Each row MUST display the work item as the peek overview header does (identifier, title, state, priority, project).
- **FR-013**: Typing in a cell MUST create or update the person's single timesheet-source entry for that work item and day, and MUST NOT alter entries from other sources.
- **FR-014**: Submitting with zero hours MUST be allowed.
- **FR-015**: Only the owner MAY view or change their timesheet through the personal timesheet screens.

**Calendar suggestions**

- **FR-016**: Each person MUST have at most one calendar feed per workspace; its address MUST be stored encrypted and only the host MUST ever be shown back.
- **FR-017**: Feeds MUST be read every 15 minutes while the person has opened their timesheet in the last 7 days, and on Sync now (at most once per minute per person).
- **FR-018**: Suggestions MUST be generated for events of the current and previous week, ignoring all-day events and events marked free, and each (event, occurrence) MUST yield at most one suggestion.
- **FR-019**: The panel MUST show the last sync time and, after a failed read, the HTTP status or error name and the first 2 KB of the response, as inert text.
- **FR-020**: Feed fetching MUST follow at most 5 redirects, time out at 20 seconds, stop reading at 5 MB, and MUST check every destination (initial and each redirect, at the time of connection) against the public-address rule unless the host or range is on the workspace's network-servers list; link-local and cloud-metadata addresses MUST always be blocked.
- **FR-021**: After 10 consecutive failures the feed MUST pause and the person MUST be notified.
- **FR-022**: Disconnecting MUST delete the stored address and all unconverted suggestions.

**Approval**

- **FR-023**: On submission the system MUST pick one approver per the routing rule in User Story 3, MUST never route a week to its own author when anyone else qualifies, MUST store the approver, and MUST show "Goes to: <name>" before submission.
- **FR-024**: Only the week's approver or a workspace admin MAY approve or reject; reject MUST require a reason.
- **FR-025**: Approving MUST be refused if the week changed after the approver loaded it, MUST set the week and every entry approved atomically with who and when recorded, and MUST leave no window in which another write can alter the week.
- **FR-026**: Approved entries MUST NOT be editable, movable or deletable by anyone through any route; deleting a work item or project with approved time MUST be refused with a message pointing to the time.
- **FR-027**: Only workspace admins MAY reopen an approved week, and only if it is in no export marked as sent.
- **FR-028**: Approvers MUST be notified of submitted weeks, and authors of approvals and rejections, in-app and by email.
- **FR-029**: The Approvals page MUST refresh after every approve/reject action batch and MUST show the approver the week's comments; approvers MUST be able to comment on a week and the author MUST see the comments.
- **FR-030**: Approvers MUST see entry detail only for projects they can access; for other projects only project name and hours.

**Rates, reports and exports**

- **FR-031**: The rate card (default bill and cost rate per person; optional per-project bill-rate overrides; effective-from date; currency) MUST be visible and editable only by billing managers and workspace admins; changes MUST be audited with who and when.
- **FR-032**: Rates, values, amounts, cost and margin MUST be returned only to billing managers and workspace admins, in every screen, API response, notification, export and cached report.
- **FR-033**: Reports MUST include only projects the viewer belongs to, except for billing managers and workspace admins, who see all.
- **FR-034**: Built-in and saved reports MUST open in under 1.5 seconds at the 95th percentile for workspaces with up to 2 million entries.
- **FR-035**: Report results MAY be reused for up to 10 minutes, but only between viewers whose access (project scope and cost visibility) is identical; reused results MUST show when they were computed; changes to entries are not required to refresh them in that window.
- **FR-036**: Saved reports MUST be listed for everyone allowed to open reports and shareable by link; the link MUST apply each opener's own access.
- **FR-037**: Billing and payout exports MUST include approved entries only, read live; MUST be restricted to billing managers and workspace admins; MUST be recorded with who ran them, scope, period and file; and MUST be markable as sent.
- **FR-038**: Exports MUST fix the rates used at generation time and MUST neutralise spreadsheet formula characters in text fields.
- **FR-039**: Payout export MUST produce one file per currency.

**Settings and activity**

- **FR-040**: Workspace admins MUST be able to set default approver, rounding (1, 5, 6 or 15 minutes), calendar suggestions on/off and the network calendar-servers list (hostnames or CIDR ranges); the billing-manager flag MUST be settable only by workspace admins.
- **FR-041**: Project admins MUST be able to set Client name and Billable by default; the instance MUST have a feature switch for time tracking.
- **FR-042**: Entry create, update and delete MUST be recorded in the work item's activity, and submit, approve, reject, reopen and post-submission edits in the week's activity, each with actor and time. Rate values MUST NOT appear in work-item activity.
- **FR-043**: The feature MUST behave identically on Cloud and self-managed installations, including calendar servers on private networks.
- **FR-044**: The system MUST record the adoption, approval-health, calendar, report-latency and cache-hit measures needed to evaluate the Success Criteria.

### Key Entities

- **Time entry**: one block of time by one person on one work item on one date, with minutes, description, billable flag, source and approval state mirroring its week.
- **Timesheet**: one person's week in one workspace, with status (draft, submitted, approved), approver, submission and approval details and rejection reason.
- **Timesheet row**: a work item pinned to a week, with order, kept even without hours.
- **Running timer**: a person's single active timer on a work item and its start time.
- **Calendar feed**: a person's stored (encrypted) calendar address, host, last sync, last status and response excerpt, failure count and paused state.
- **Calendar suggestion**: one event occurrence offered as potential time, optionally linked to a work item and, once converted, to its entry.
- **Member rate**: a bill and cost rate for a person, optionally per project, with currency and effective-from date.
- **Billing-manager flag**: a workspace-membership attribute independent of role.
- **Project client name / billable default**: project attributes used for grouping, exports and default billable state.
- **Time report**: a saved named report definition.
- **Time export**: a billing or payout export with scope, period, resulting file(s), creator and sent marker.
- **Week activity**: the audit trail of a timesheet's lifecycle and post-submission edits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability testing, 90% of participants log a time entry in under 10 seconds from the work item, the timesheet grid or a calendar suggestion.
- **SC-002**: 100% of entries in every billing and payout export belong to approved weeks (verified by audit across all exports in the beta).
- **SC-003**: Zero rates, values, amounts, costs or margins are visible to non-privileged users across screens, API responses, files and notifications (verified by a permission test sweep of every surface).
- **SC-004**: Median time from submission to approval is under 24 hours in the design-partner beta.
- **SC-005**: Built-in and saved reports open in under 1.5 seconds for 95% of opens on workspaces with up to 2 million entries, including 60 people opening the same report within a few minutes.
- **SC-006**: In the Monday review scenario, all viewers with the same access see identical figures for a shared report, and no viewer ever sees data outside their access.
- **SC-007**: At least 60% of weekly active users of tracked projects in the beta submit a timesheet in a given week, and at least 40% of calendar suggestions shown are converted or dismissed by the end of the week.
- **SC-008**: The monthly manual reconciliation between Plane and a second tool is eliminated for the four design partners, confirmed at the go/no-go call.
- **SC-009**: Calendar-related support tickets from unreadable feeds fall by at least 50% versus the previous integration baseline, because status and response are visible in the panel.
- **SC-010**: Support tickets asking how to connect an external time tool drop by at least 50% within two quarters of general availability.
- **SC-011**: No feed fetch ever reaches an address that is neither public nor explicitly allowed by the workspace admin, confirmed by security testing including redirects and name-resolution changes.

## Assumptions

- **Rates privacy overrides display parity (PRD conflict resolved)**: The PRD shows each entry's value in the Time tab and a Value column in all reports to everyone, but also requires rates to stay private. Because value ÷ hours reveals the rate, value and amount are shown only to billing managers and workspace admins; others see hours. Project leads who want to see cost to the client need the billing-manager flag.
- **Report sharing (PRD conflict resolved)**: "Everyone sees the same numbers" means everyone with the same access. Cached results are never shared across different access levels.
- **Workspace guests and reports**: Guests (such as client staff) log time and submit weeks but cannot open reports, to avoid exposing contractors' hours to clients. Guests who are routed as approver can use Approvals. A guest may hold the billing-manager flag, which gives them the reports and exports access of that flag.
- **Contractor definition**: Plane has no contractor attribute. The payout export covers every person with approved hours in scope who has a cost rate, and admins choose the people when generating it.
- **Open questions from the PRD, decided for v1**: the timer is server-side and shared across devices, with the most recently started timer winning on conflict; no non-billable reason picklist; one payout file per currency; week start fixed to Monday; logged time on cycle and module progress charts is deferred.
- **CSV import of a week** is not in this release; the shared work-item reference resolution is built so it can be reused later.
- **Rounding** rounds up to the next multiple of the chosen step, at save time, and never changes past entries.
- **Dates**: an entry's date is chosen by the person and may not be in the future by more than one day; weeks are in the person's current profile timezone at the time of entry.
- **Notifications** use the existing in-app and email channels; if email is not configured on a self-managed instance, in-app notifications still work.
- **Calendar scope**: read-only feed access only; Plane never writes to calendars. Events with no identifier have no work item until the person chooses one.
- **Work-item and project deletion** with approved time is refused; with open time it proceeds and removes the open entries after warning the user.
- **Time-estimate display** uses the work item's existing estimate; no new estimate behavior is introduced.
- **Dependencies**: existing project settings (lead, time-tracking toggle), workspace member management, notifications and email, file storage and export delivery, background jobs and scheduling, the public API key system and the existing outbound-URL safety check.
- **Out of scope**: invoicing, payments and tax; payroll for employees; automatic activity capture; changes to estimates; two-way calendar sync.
