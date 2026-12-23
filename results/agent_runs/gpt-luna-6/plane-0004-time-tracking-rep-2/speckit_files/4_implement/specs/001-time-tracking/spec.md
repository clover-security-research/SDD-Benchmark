# Feature Specification: Time Tracking

**Feature Branch**: `[001-time-tracking]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Time Tracking — Worklogs, Timesheets & Billable Reports, based on the supplied product requirements document.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log and review work-item time (Priority: P1)

A member or guest records time against a work item using a timer or a manual entry, then reviews the hours recorded on that item. Project admins can correct entries for people in their project. People can see hours without seeing private billing or cost rates.

**Why this priority**: Reliable work-item time entry is the foundation for timesheets, approvals, reporting, billing, and contractor payouts.

**Independent Test**: Enable time tracking for a project, log time as a project member and as a guest, and verify each person's entry and the work item's totals. Verify a project admin can correct a project member's entry and that an ordinary member cannot see rate-derived values.

**Acceptance Scenarios**:

1. **Given** time tracking is enabled for a project, **When** a member starts and stops a timer on one of its work items, **Then** a time entry is recorded with its date, duration, source, and optional description.
2. **Given** a timer is running for a person, **When** that person starts a timer on another work item, **Then** the first timer stops and its elapsed time is saved before the new timer runs.
3. **Given** a project member or guest can access a work item in a time-tracking-enabled project, **When** they enter a duration manually, **Then** the entry is recorded for that person and appears in the work item's Time view with the billable default set by the project.
4. **Given** a work item is archived or closed but its project still has time tracking enabled, **When** an authorized person logs time, **Then** the entry is accepted.
5. **Given** time tracking is disabled for a project's work item, **When** anyone attempts to log time there, **Then** the entry is refused with a clear explanation.
6. **Given** a project admin and an ordinary project member open the same work item's Time view, **When** entries are displayed, **Then** both can see the hours and descriptions, while only billing managers and workspace admins can see rate-derived values.

---

### User Story 2 - Complete and submit a weekly timesheet (Priority: P1)

A member or guest reviews one weekly timesheet spanning their projects, adds work items they plan to report against, fills in hours for each day, and submits the week to its designated approver.

**Why this priority**: A consolidated weekly view makes time easier to enter and provides the unit of work that approvers review and finance uses.

**Independent Test**: Add rows by search and by pasted identifier, enter and edit hours across multiple days and projects, and submit the week. Confirm timer and manual entries appear in the same grid and that a zero-hour week can be submitted.

**Acceptance Scenarios**:

1. **Given** a person opens a week, **When** their timesheet is shown, **Then** it contains Monday through Sunday in their local time zone and includes every work item with logged time that week.
2. **Given** a person adds a work item using a recent-item search, a work-item link, an identifier, or a work-item UUID, **When** the item is resolved, **Then** the row shows its identifier, title, state, priority, and project.
3. **Given** a person adds a row but has not entered time for it, **When** they leave and return to that week, **Then** the row remains available.
4. **Given** the person has timer, manual, or calendar-converted entries for a day, **When** they open that day's cell, **Then** the timesheet reflects the recorded time and permits them to correct it while the week is not approved.
5. **Given** a week has no hours, **When** its owner submits it, **Then** the week is submitted for approval.
6. **Given** a week is submitted but not approved, **When** its owner corrects an entry, **Then** the change is saved and included in the week's activity without requiring recall and resubmission.

---

### User Story 3 - Approve submitted weeks (Priority: P1)

A project lead or designated fallback approver reviews the submitted weeks routed to them, asks for corrections when needed, and approves or rejects each week. Workspace admins can manage any approval and reopen approved weeks when permitted.

**Why this priority**: Approval makes submitted hours trustworthy for billing and payouts while allowing normal corrections before approval.

**Independent Test**: Submit weeks for people with and without a project lead, review them as the routed approver and as an unrelated member, and verify approve, reject, edit, and reopen behavior.

**Acceptance Scenarios**:

1. **Given** a person submits a week with entries across projects, **When** the approver is determined, **Then** it goes to the lead of the project with the most logged minutes, with ties resolved by the project of the most recent entry.
2. **Given** the primary project has no lead, **When** the week is submitted, **Then** it goes to the workspace's default approver, or to all workspace admins if no default is set.
3. **Given** a person submits a week with no entries, **When** the approver is determined, **Then** it goes to the workspace's default approver, or to all workspace admins if no default is set.
4. **Given** a person submits a week, **When** it enters the approval queue, **Then** the approver is notified in the application and by email.
5. **Given** an approver or workspace admin reviews a submitted week, **When** they approve it, **Then** the week and its entries become approved and record who approved them and when.
6. **Given** an approver or workspace admin comments on a submitted week, **When** the comment is saved, **Then** it is visible to the owner in the week's review activity.
7. **Given** an approver or workspace admin rejects a submitted week, **When** they provide a reason, **Then** the week returns to draft with that reason and the owner can correct and resubmit it.
8. **Given** a week is approved, **When** anyone other than a workspace admin tries to change or delete its entries, **Then** the change is refused.
9. **Given** an approved week is not part of an export marked as sent, **When** a workspace admin reopens it, **Then** it returns to submitted. **Given** it is part of an export marked as sent, **When** an admin tries to reopen it, **Then** the action is refused.
10. **Given** a work item has approved time, **When** someone tries to delete that work item, **Then** deletion is refused with an explanation that approved time must be addressed first.

---

### User Story 4 - Use calendar suggestions to fill a timesheet (Priority: P2)

A person connects a read-only calendar feed, sees meetings from the current and previous week as suggestions, and converts relevant meetings into time entries.

**Why this priority**: Calendar suggestions reduce the effort of reconstructing meeting time and help teams keep timesheets complete.

**Independent Test**: Connect a calendar feed containing timed, all-day, free, recurring, and work-item-referenced events. Verify the visible suggestions, conversion, sync status, and disconnect behavior.

**Acceptance Scenarios**:

1. **Given** calendar suggestions are enabled, **When** a person connects a calendar feed, **Then** its address is kept private and the person can see its host and last-sync status.
2. **Given** the feed contains events in the current or previous week, **When** it syncs, **Then** timed busy events appear as suggestions, and all-day or free events do not.
3. **Given** an event title or description contains a work-item identifier, **When** it appears as a suggestion, **Then** the matching work item is preselected; otherwise, the person can select a work item.
4. **Given** a person converts a suggestion, **When** the conversion completes, **Then** a time entry is created and the suggestion cannot be converted a second time.
5. **Given** a feed cannot be read, **When** the person views calendar settings, **Then** they can see the failure status and a limited excerpt of the response to help diagnose the problem.
6. **Given** a person disconnects a feed, **When** disconnection completes, **Then** the feed address and unconverted suggestions are removed while existing time entries remain.

---

### User Story 5 - Manage rates and run reports and exports (Priority: P1)

Billing managers and workspace admins maintain bill and cost rates, review utilization and profitability, and export approved hours for client billing or contractor payouts. Other workspace members can review hours within their project access without seeing private costs or rates.

**Why this priority**: Approved time must become useful to project leads and finance, while protecting sensitive rate and cost information.

**Independent Test**: Set effective-dated rates, run built-in and saved reports as users with different access, and generate billing and payout exports. Confirm only approved time enters exports and sensitive values are limited to authorized users.

**Acceptance Scenarios**:

1. **Given** a billing manager or workspace admin maintains rates, **When** they set a person's default bill and cost rates or a project bill-rate override with an effective date, **Then** entries use the applicable rate for their work date.
2. **Given** an ordinary member or guest opens rate settings, **When** they attempt to view or change rates, **Then** access is denied.
3. **Given** a workspace member runs a report, **When** results are returned, **Then** they include only projects the viewer belongs to and show hours, billable hours, approved hours, and billable value.
4. **Given** a billing manager or workspace admin runs a report, **When** results are returned, **Then** they may also see cost and margin.
5. **Given** a user creates an ad-hoc or saved report, **When** they choose a date range, grouping, and filters, **Then** results reflect those choices; saved reports are available to workspace users while each viewer's results respect their access.
6. **Given** a billing manager or workspace admin requests a billing export or contractor payout export, **When** the export is generated, **Then** it includes approved entries only and the relevant date, person, work item, description, hours, and applicable rates and amounts.
7. **Given** an authorized user marks an export as sent, **When** the action completes, **Then** the export is recorded and any included approved weeks cannot be reopened.

---

### Edge Cases

- A member works across projects in different time zones; the timesheet week and date are based on the member's configured time zone, and a week starts Monday.
- A person's timer is started in another browser or on another device; they see the same running timer and can stop it there.
- A duration is below one minute, above 24 hours, or affected by workspace rounding; entries must remain within the accepted duration range and use the configured rounding increment.
- Two projects have the same logged minutes in a submitted week; the project with the most recent entry determines the approver.
- No project lead or default approver is available; all workspace admins receive the approval item.
- An identifier or pasted link refers to a work item that does not exist, is inaccessible to the person, or belongs to a project with time tracking disabled; the row is not added and the person receives a clear explanation.
- A calendar feed returns a login page, an error, or an unreachable address; the failure status is visible, and repeated failures pause the feed and notify its owner.
- A recurring calendar event appears more than once or a suggestion is converted; each event occurrence can create at most one time entry.
- A report is opened by viewers with different project memberships or billing permissions; each sees only data and columns they are allowed to see.
- An export contains multiple currencies; totals must not combine amounts from different currencies into one misleading total.
- A week contains no entries, is rejected, is edited while submitted, or is reopened after approval; its state and eligibility for future approval or export remain clear.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow time to be logged only against work items in projects where time tracking is enabled. Archived and closed work items remain eligible. Attempts to log time where tracking is disabled MUST be refused with a clear explanation.
- **FR-002**: A time entry MUST record its work item, the person whose time it represents, date, duration, optional description, billable status, and source (timer, manual, timesheet, calendar, or integration). A duration MUST be at least one minute and no more than 24 hours; descriptions MUST be limited to 2,000 characters. Manual entry MUST accept common duration formats such as `1h 30m`, `1.5`, and `90m`. New entries MUST default to the project's billable setting. When a timer exceeds 24 hours, the person MUST be prompted to split the elapsed time into valid entries before saving.
- **FR-003**: A person MUST be able to run one timer at a time. Starting a timer on a different work item MUST stop and save the prior timer. When a timer stops, the person MUST be able to edit its duration, add a description, and change its billable status. The active timer MUST be available across the person's browsers and devices.
- **FR-004**: Members and guests MUST be able to log time only for themselves. A project admin MUST be able to log or edit time for people in that project, subject to approval locks.
- **FR-005**: A person MUST be able to edit or delete their own entries until the associated week is approved. Approved entries MUST be immutable except through an authorized workspace admin reopening the week.
- **FR-006**: Anyone allowed to open a work item MUST be able to see its Time view, total logged hours, entry list ordered newest first, and estimate and remaining time when an estimate is set. Entries MUST show the person, date, duration, description, and billable status. Billable value and all information that reveals bill or cost rates MUST be visible only to billing managers and workspace admins.
- **FR-007**: Each person MUST have one timesheet per workspace per ISO week, beginning Monday in the person's time zone. A timesheet MUST be created when the week is first opened or an entry is first recorded.
- **FR-008**: A person's timesheet MUST show Monday through Sunday and include each work item with time recorded in the week. It MUST also retain work-item rows added without time.
- **FR-009**: A person MUST be able to add a timesheet row by selecting a work item they were assigned to, created, commented on, or logged time against in the past 30 days, or by entering a link, identifier, or UUID. The resolved row MUST show the work-item identifier, title, state, priority, and project.
- **FR-010**: Timesheet cells MUST reflect and allow updates to the person's time entries from timers, manual entry, calendar conversion, and integrations. The workspace's selected rounding increment MUST be applied consistently to saved time.
- **FR-011**: A person MUST be able to submit a week with or without time entries. Submitted weeks MUST remain editable by their owner and eligible project admins until approved; changes MUST be included in the week's activity.
- **FR-012**: On submission, the system MUST route a week to the lead of the project with the most time recorded; if tied, it MUST use the project of the most recent entry. If that project has no lead, the workspace default approver MUST receive it; without a default, all workspace admins MUST receive it. A week with no entries MUST go to the default approver or, if none is configured, all workspace admins. The selected approver MUST be shown to the owner before submission and stored for the submission.
- **FR-013**: The assigned approver or a workspace admin MUST be able to comment on, approve, or reject a submitted week. The review MUST show the person, total hours, billable hours, and entries grouped by project. Rejection MUST require a reason and return the week to draft. Approval MUST lock the week and all its entries, recording the approver and approval time. Multiple selected weeks MUST be approvable in one user action. Submission MUST notify the approver in the application and by email.
- **FR-014**: Only workspace admins MUST be able to reopen an approved week, and only if it is not included in an export marked as sent. Deletion of a work item with approved time MUST be refused with an explanation.
- **FR-015**: Each person MUST be able to connect one read-only calendar feed per workspace. The full feed address MUST never be shown after saving; only its host may be displayed. Feed disconnection MUST remove the address and unconverted suggestions.
- **FR-016**: Calendar suggestions MUST cover timed, busy events in the current and previous week. Events containing a recognizable work-item identifier MUST be prefilled with that item. Suggestions MUST be convertible at most once; converted entries MUST remain if the feed is disconnected.
- **FR-017**: A connected calendar feed MUST be checked every 15 minutes while its owner has opened a timesheet in the prior seven days. Feed status MUST show the last sync time and provide a manual sync action limited to once per minute. When a read fails, the person MUST be shown its status and a response excerpt no longer than 2 KB. After ten consecutive failures, the feed MUST pause and its owner MUST be notified.
- **FR-018**: Workspace admins MUST be able to configure the default approver, calendar suggestions, authorized calendar servers on the customer's network, workspace billing managers, and the workspace time rounding increment of 1, 5, 6, or 15 minutes. Connected feeds MUST support commonly published read-only calendars, including feeds hosted on admin-authorized internal calendar servers. Monday MUST remain the fixed week start. Project admins MUST be able to enable time tracking and set the project's client name and default billable status.
- **FR-019**: Billing managers and workspace admins MUST be able to maintain a default bill rate and cost rate for each person and project-specific bill-rate overrides, each with a currency and effective date. Entries MUST use the applicable rates effective on their date.
- **FR-020**: Only billing managers and workspace admins MUST be able to view or edit rates, cost, margin, and other information that reveals those rates.
- **FR-021**: Workspace members and guests MUST be able to view built-in and custom time reports limited to projects they belong to. Workspace admins and billing managers MUST be able to view reports across all projects. Cost and margin MUST be returned only to billing managers and workspace admins.
- **FR-022**: Reports MUST include built-in views for utilization by person, hours by project, and profitability by project. Reports MUST support date ranges, grouping by project, person, client, week, or label, and filtering by project, person, billable status, and approval status. They MUST include hours, billable hours, approved hours, and billable value when permitted. Authorized users MUST be able to save reports for workspace access and share a link to the saved report.
- **FR-023**: Billing managers and workspace admins MUST be able to generate monthly billing exports scoped to a client or project and monthly contractor payout exports. Billing exports MUST include approved billable entries only; payout exports MUST include approved contractor hours valued at the applicable cost rate. Exports MUST support a standard CSV format, and billing exports MUST also support a Xero-ready CSV format. Users MUST be able to mark an export as sent.
- **FR-024**: Authorized integrations and weekly imports MUST be able to create and access time entries subject to the same project, identity, and approval rules as user interactions. Row references supplied as links, identifiers, or UUIDs MUST resolve consistently across the timesheet, integrations, and imports.
- **FR-025**: Creating, editing, or deleting a time entry and submitting, approving, rejecting, or reopening a week MUST be recorded in the relevant work-item or weekly activity history. Exports MUST record who generated them.

### Key Entities *(include if feature involves data)*

- **Time entry**: A person's dated duration of work on one work item, including description, billable status, source, and applicable rate-derived value.
- **Timesheet**: One person's week of work across projects, with draft, submitted, or approved status, a routed approver, and review history.
- **Timesheet row**: A work item retained on a person's weekly timesheet even when no time has yet been entered for it.
- **Running timer**: A person's currently active timer associated with one work item and a start time.
- **Calendar feed**: A person's private, read-only calendar connection, its sync status, and any unconverted meeting suggestions.
- **Calendar suggestion**: A timed calendar event that may be linked to a work item and converted into a time entry.
- **Rate**: A person's effective-dated bill or cost rate, with an optional project-specific bill-rate override.
- **Billing manager**: A workspace member with permission to manage rates and access costs, margins, and exports.
- **Time report**: A built-in, custom, or saved view of time grouped and filtered for a reporting period.
- **Time export**: A monthly billing or payout file created from approved time and marked with its sending status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability checks, at least 90% of participants can record a work-item time entry from the work item, weekly grid, or calendar suggestion in under 10 seconds after the relevant view is open.
- **SC-002**: 100% of a person's time for a given week appears in one timesheet spanning all of their projects, which can be completed without opening project-specific timesheets.
- **SC-003**: 100% of time included in generated billing and payout exports is approved before export generation.
- **SC-004**: In permission checks, no user without billing-manager or workspace-admin privileges can see a bill rate, cost rate, cost amount, margin, or another value that reveals a restricted rate.
- **SC-005**: Built-in and saved reports open within 1.5 seconds at the 95th percentile for workspaces with up to two million time entries.
- **SC-006**: At least 90% of representative calendar events with a recognizable work-item identifier are prefilled with the correct work item, and every eligible timed busy event from the current and previous week is offered as a suggestion after successful sync.
- **SC-007**: Users can distinguish a failed calendar read from a successful sync using the displayed last-sync status and bounded response excerpt, without exposing the full feed address.
- **SC-008**: The complete set of worklog, timesheet, approval, reporting, and export flows is available to users on both Cloud and self-managed deployments.

## Assumptions

- The existing project time-tracking switch controls whether time may be logged for that project's work items.
- The person's configured profile time zone determines weekly boundaries; Monday is fixed for v1, and UTC is used when no time zone is configured.
- The workspace rounding preference applies to the nearest selected increment when an entry is saved; the default is one-minute precision.
- A running timer is shared across the person's browsers and devices. Starting a different timer closes the prior timer and saves its elapsed duration without requiring a second confirmation.
- Workspace admins and billing managers are the only roles allowed to see rate-derived information. This follows the explicit confidentiality goal where the work-item display requirement would otherwise expose bill rates to every project member.
- A saved report shares its definition and link across the workspace, but its results and columns remain scoped to each viewer's project membership and billing permissions.
- Payout exports containing multiple currencies are separated into one file per currency, and totals are never combined across currencies. A rate's effective currency is used for the entry date.
- A non-billable reason picklist, non-Monday week starts, cycle or module progress charts, invoicing, payments, payroll, and automatic activity capture are outside v1.
- Calendar connections are read-only; only recognized timed busy events are suggested. Unconverted suggestions are removed on disconnect, while converted entries remain.
- The rate card and report access rules apply to guests and members consistently; guests can log and submit their own time but do not gain billing privileges by being a project lead.
