# Feature Specification: Time Tracking

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Add work-item time logging and timers, weekly timesheets, calendar suggestions, submission and approval, private billing rates, reports, and billing and contractor payout exports for Cloud and self-managed workspaces."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time against work (Priority: P1)

A workspace member or guest records time against an enabled project's work item, using a timer or a manual entry. They can see their entries and work-item totals, while authorized project admins can correct entries for people in their project.

**Why this priority**: Recording accurate time is the foundation for timesheets, approvals, reports, and exports, and replaces the separate tracker users maintain today.

**Independent Test**: Enable time tracking for a project, record time as a project member and a guest, then verify that both entries appear against the correct work item and that a project admin can make an allowed correction.

**Acceptance Scenarios**:

1. **Given** time tracking is enabled for a project, **When** a member or guest logs time on one of its work items, **Then** the entry records the person, date, duration, description if supplied, billable status, and how it was recorded, and the creation appears in the work item's activity.
2. **Given** a person has a timer running, **When** they start a timer on another work item, **Then** the first timer stops and its elapsed time is saved before the new timer runs.
3. **Given** a timer has been stopped, **When** its entry form opens, **Then** the person can adjust the duration, add a description, and set billable status before saving.
4. **Given** a person enters a duration as hours and minutes, decimal hours, or minutes, **When** the entry is saved, **Then** it is stored as the equivalent whole number of minutes from 1 through 1,440.
5. **Given** time tracking is disabled for a project's work item, **When** someone tries to log time, **Then** the entry is refused with a clear explanation that time tracking is disabled.
6. **Given** a work item is archived or closed but its project has time tracking enabled, **When** someone records wrap-up time, **Then** the entry is accepted.
7. **Given** a person has an unapproved entry, **When** its owner or an authorized project admin edits or deletes it, **Then** the change is saved and recorded in activity; a person cannot record or edit time as another person unless they are a project admin for that project.
8. **Given** an enabled work item has entries, **When** a person who can view the work item opens its Time tab, **Then** they see entries newest first and totals for logged, estimated (when available), and remaining time.
9. **Given** an entry falls in an approved week, **When** anyone tries to edit or delete it, **Then** the change is refused; deleting a work item with approved time is also refused with an explanation pointing to its time records.
10. **Given** an external integration records time for a person, **When** the entry is submitted, **Then** the same project availability, ownership, and approval-locking rules apply as for an entry recorded in Plane.
11. **Given** time tracking is available in a Cloud or self-managed workspace, **When** the project enables the feature, **Then** the same time-entry and timesheet behavior is available in either deployment.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens their workspace timesheet, adds work items they have worked on or plan to work on, and enters hours for each day across their projects. Members and guests manage only their own timesheet.

**Why this priority**: The weekly grid makes it practical to review and submit work across projects in one place, including time already entered through timers or work-item forms.

**Independent Test**: Add a work-item row by searching and by pasting its link or identifier, enter hours on multiple days, and confirm the grid combines those hours with existing entries while retaining unused rows.

**Acceptance Scenarios**:

1. **Given** a person opens a week, **When** the timesheet is displayed, **Then** it has Monday-through-Sunday columns in the person's timezone and includes all work items with logged time that week.
2. **Given** a person adds a row, **When** they search recent work or paste a work-item link, identifier, or UUID, **Then** the matching work item is resolved and shown with its identifier, title, state, priority, and project.
3. **Given** a person adds a work item without entering hours, **When** they leave and return to the timesheet, **Then** the row remains available for that week.
4. **Given** a person records time from the grid, a timer, a manual work-item entry, or a converted calendar suggestion, **When** the timesheet is refreshed, **Then** the time is reflected in the matching work-item and day cells without duplication.
5. **Given** recent work is suggested for a person, **When** the suggestions are generated, **Then** they include work items assigned to, created by, commented on, or logged on by that person during the previous 30 days.
6. **Given** a person opens a week for the first time or records its first entry, **When** the timesheet is created, **Then** that person has exactly one timesheet for that week.
7. **Given** a timesheet has zero hours, **When** its owner submits it, **Then** submission is allowed, including for a holiday week.
8. **Given** a person imports a CSV of weekly time rows, **When** the rows identify work items by link, identifier, or UUID, **Then** each row resolves to the same work item it would resolve to when added manually.

---

### User Story 3 - Use calendar suggestions (Priority: P2)

A person connects one calendar feed to their workspace timesheet and converts meeting suggestions into time entries, reducing manual entry. They can inspect sync health and disconnect the feed.

**Why this priority**: Calendar suggestions reduce the effort that prevents people from completing timesheets, especially in meeting-heavy teams.

**Independent Test**: Connect a readable calendar feed, view a week with timed events, convert an event with and without a work-item identifier, then disconnect and verify the feed and remaining suggestions are removed.

**Acceptance Scenarios**:

1. **Given** calendar suggestions are enabled, **When** a person connects an ICS calendar feed, **Then** Plane stores its address securely and shows only its host in settings.
2. **Given** the connected feed has events in the current or previous week, **When** suggestions are shown, **Then** timed events marked busy are offered and all-day or free events are omitted.
3. **Given** an event title or description contains a recognizable work-item identifier, **When** its suggestion is shown, **Then** that work item is preselected; otherwise the person can choose one before converting the suggestion to an entry.
4. **Given** a calendar feed is connected, **When** its owner opens the calendar panel, **Then** they see the last sync time and can request a sync no more than once per minute.
5. **Given** the feed cannot be read, **When** the owner views sync details, **Then** they see the HTTP status or error and at most the first 2 KB of the response for diagnosis.
6. **Given** a feed has failed ten consecutive reads, **When** the failure threshold is reached, **Then** the feed is paused and its owner is notified.
7. **Given** a feed is disconnected, **When** disconnection completes, **Then** its address and unconverted suggestions are removed.
8. **Given** an organization allows named calendar servers on its own network, **When** a member connects a feed from one of those servers, **Then** suggestions can be read from that approved server; other feeds must resolve to public addresses.

---

### User Story 4 - Submit and approve a week (Priority: P1)

A person submits their week to the appropriate lead or workspace approver. The approver can review entries, comment, reject with a reason, or approve one or several weeks. The author can continue correcting a submitted week until approval.

**Why this priority**: Approval creates the trusted record used for billing and contractor payouts, while editable submissions avoid the recall-and-resubmit delays teams have experienced elsewhere.

**Independent Test**: Submit a week with entries across projects, verify its approver and notification, edit it while submitted, then test rejection and resubmission followed by approval and locking.

**Acceptance Scenarios**:

1. **Given** a person is ready to submit a week, **When** the timesheet is submitted, **Then** its approver is identified using the project with the most logged minutes, with ties going to the project of the latest entry; the project lead is chosen, then the workspace default approver, then all workspace admins if neither is set.
2. **Given** a week is awaiting submission, **When** its owner views it, **Then** the approver is shown before submission.
3. **Given** a week is submitted, **When** submission completes, **Then** the approver is notified in-app and by email and the submission is recorded in week activity.
4. **Given** a week is submitted but not approved, **When** its author corrects entries, **Then** the edits are saved, visible to the approver, and recorded in activity without recalling the week.
5. **Given** a week is submitted, **When** its approver or a workspace admin rejects it, **Then** a reason is required, the week returns to draft, and its owner can correct and resubmit it.
6. **Given** a submitted week is ready for review, **When** its approver or a workspace admin approves it, **Then** the week and every entry in it become approved and the approver and approval time are recorded.
7. **Given** an approver has selected multiple weeks, **When** they choose Approve selected, **Then** each selected week is approved individually and removed from the pending queue.
8. **Given** a week is approved, **When** its owner attempts to change its entries, **Then** the entries remain locked; a workspace admin may reopen the week only if it has not been marked as sent in an export.
9. **Given** an approver reviews a submitted week, **When** they leave a comment, **Then** the comment is visible with the week's activity.
10. **Given** a rejected week is resubmitted, **When** approval routing is calculated again, **Then** its approver is determined from the updated entries and current project leads and workspace default.

---

### User Story 5 - Maintain private billing rates (Priority: P2)

A billing manager or workspace admin maintains default rates for people and optional project-specific bill rates. Other workspace members and guests work with hours without seeing personal rates or costs.

**Why this priority**: Rates are needed to calculate useful financial reports and exports, and keeping them private is an explicit requirement from finance and engineering stakeholders.

**Independent Test**: Set effective-dated rates and a project override, then inspect the rate card, a work-item time view, and reports as a billing manager, an admin, a regular member, and a guest.

**Acceptance Scenarios**:

1. **Given** a billing manager or workspace admin opens billing rates, **When** they set a person's bill and cost rates or a project's bill-rate override with an effective date and currency, **Then** the rates are available for time on and after that date.
2. **Given** an entry has a date covered by a rate, **When** its value is calculated, **Then** the effective rate for that entry date is used, with a project bill-rate override taking precedence over the person's default bill rate.
3. **Given** a billable or cost amount is calculated, **When** the entry's duration and effective rates are applied, **Then** billable value equals billable hours multiplied by bill rate, cost equals logged hours multiplied by cost rate, and margin equals billable value minus cost.
4. **Given** a member or guest is not a billing manager or workspace admin, **When** they view entries or reports, **Then** they see hours and billable status but no bill rate, cost rate, value, cost, or margin that could reveal rates.
5. **Given** a workspace admin grants or removes billing-manager status, **When** the change is saved, **Then** that person's access to rates, financial report columns, and exports changes accordingly.

---

### User Story 6 - Review and share time reports (Priority: P2)

Workspace members review utilization and hours through built-in or saved reports. Billing managers and workspace admins can also review value, cost, and margin. Shared reports respect each viewer's access to projects and financial information.

**Why this priority**: Reports help leads understand where time went and let finance evaluate client profitability without reconciling separate tools.

**Independent Test**: Run built-in and custom reports with different project memberships and roles, save and share a report, and verify its scope and columns for each viewer.

**Acceptance Scenarios**:

1. **Given** a workspace member opens Reports, **When** they choose a built-in or custom report, **Then** they can review utilization by person, hours by project, or profitability by project, and can group results by project, person, client, week, or label with project, person, billable, and approval-status filters.
2. **Given** a report is run, **When** its results are displayed, **Then** authorized viewers see hours, billable hours, approved hours, and billable value; only billing managers and workspace admins see cost and margin.
3. **Given** a viewer is not an admin or billing manager, **When** they view a report or shared report link, **Then** results include only projects they belong to; admins and billing managers can see all workspace projects.
4. **Given** a member saves a report, **When** another authorized member opens it from the workspace sidebar or a shared link, **Then** they see the same report definition and results for the projects and financial fields they are permitted to access.
5. **Given** a workspace contains up to 2 million time entries, **When** built-in or saved reports are opened, **Then** at least 95% display within 1.5 seconds.
6. **Given** time entries change after a report is calculated, **When** someone opens that report within ten minutes, **Then** they see the same report figures as other viewers with the same permissions; after that freshness window, the report reflects updated entries. Exports use current approved entries.

---

### User Story 7 - Export approved time (Priority: P2)

Billing managers and workspace admins create monthly billing exports for a client or project and payout exports for contractors. Finance can mark an export as sent, preserving the record used for payment and preventing later reopening of included weeks.

**Why this priority**: Approved exports replace manual month-end reconciliation for client billing and hourly contractor payouts.

**Independent Test**: Create billing and payout exports for a month containing approved and unapproved entries, confirm only eligible approved entries are included, and mark an export as sent.

**Acceptance Scenarios**:

1. **Given** a billing manager or workspace admin selects a client or project and month, **When** they create a billing export, **Then** it includes approved billable entries with date, person, work item, description, hours, applicable bill rate, and amount, in standard CSV or Xero-ready CSV format.
2. **Given** a billing manager or workspace admin selects a month, **When** they create a contractor payout export, **Then** it includes approved contractor hours multiplied by their applicable cost rate.
3. **Given** an export is prepared, **When** the selected period contains draft or submitted entries, **Then** those entries are excluded.
4. **Given** an export has been sent, **When** a workspace admin tries to reopen a week included in it, **Then** reopening is refused.
5. **Given** rates in a selected export period use more than one currency, **When** the export is generated, **Then** the result is separated into one file per currency.

## Edge Cases

- A timer may run across browser sessions; its elapsed time continues from when the person started it, and they still have only one running timer.
- Entries may be recorded on closed or archived work items, but only when the project's time-tracking setting is enabled.
- A person can submit a week with no entries or with zero hours, and added work-item rows remain even if no hours are entered.
- A week containing entries from several projects routes to the lead of the project with the most minutes; a tie is resolved by the latest entry. If no lead or default approver exists, every workspace admin can review it.
- A submitted week remains editable until approval. An approved week cannot change unless an admin reopens it, and a week in a sent export cannot be reopened.
- Calendar feeds can redirect; redirects are limited to five. A feed that fails ten times is paused. Sync requests are limited to one per minute.
- Financial report fields and rate-derived values must not be exposed through work-item views, reports, shared links, or exports to unauthorized roles.
- A report shared with people who have different project access or financial permissions shows each viewer only the data and fields allowed for that viewer.
- A month or project with more than one currency produces separate export files by currency; the feature does not convert rates between currencies.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow members and guests to log time only on work items whose project has time tracking enabled. It MUST accept entries on archived or closed work items in enabled projects and explain when time tracking is disabled.
- **FR-002**: Each time entry MUST identify a work item, the person whose time is recorded, a date, a duration from 1 to 1,440 minutes, an optional description of at most 2,000 characters, billable status, and whether it came from a timer, manual entry, timesheet, calendar suggestion, or external integration.
- **FR-003**: The system MUST accept duration input in hours and minutes, decimal hours, or minutes and store the equivalent whole-minute duration.
- **FR-004**: The system MUST let a person start and stop a timer and edit the resulting duration and description before saving. A person MUST have at most one running timer; starting another MUST stop and save the previous timer.
- **FR-005**: Members and guests MUST record time as themselves. A project admin MUST be able to record, edit, or delete time for people in that project. A person MUST be able to edit or delete their own entries until the containing week is approved.
- **FR-006**: The system MUST show a Time tab to anyone who can view the work item, including its entries and logged, estimated (where available), and remaining time totals. Rate-derived amounts MUST be limited to billing managers and workspace admins.
- **FR-007**: The system MUST provide one timesheet per person per ISO week, starting Monday and shown in the person's timezone. The timesheet MUST be created on first access or first entry.
- **FR-008**: A timesheet MUST list all work items with that person's time in the week and retain added rows with no hours. Recent work MUST include items assigned to, created by, commented on, or logged on by the person during the previous 30 days. It MUST allow adding rows by resolving a work-item link, identifier, or UUID, and show each row's identifier, title, state, priority, and project.
- **FR-009**: The system MUST allow the owner to enter and update daily hours in the timesheet. Entries made by timer, manual logging, timesheet, calendar conversion, or an authorized external integration MUST appear in the corresponding timesheet cells without duplication.
- **FR-010**: The system MUST allow a zero-hour week to be submitted.
- **FR-011**: The system MUST allow one calendar feed per person per workspace, store its address securely, and show only its host after connection.
- **FR-012**: The system MUST refresh a connected feed at least every 15 minutes while its owner's timesheet has been open during the past seven days and allow manual sync at most once per minute.
- **FR-013**: Calendar suggestions MUST cover the current and previous week, omit all-day and free events, and preselect a work item when an event title or description contains a recognized identifier. Converting a suggestion MUST create a time entry; disconnecting MUST remove the feed and unconverted suggestions.
- **FR-014**: Calendar status MUST show the last sync time and, after a read failure, its HTTP status or error plus no more than 2 KB of returned content. Ten consecutive failures MUST pause the feed and notify its owner.
- **FR-015**: The system MUST permit feeds from explicitly approved customer-network hosts and MUST validate other feed destinations as public addresses before reading them. Feed redirects MUST be limited to five.
- **FR-016**: Submitting a week MUST route it to the lead of the project with the most logged minutes; ties MUST use the project of the most recent entry. A week with no logged minutes MUST go to the workspace default approver, or all workspace admins if no default is set. For other weeks, if the selected project has no lead, the workspace default approver MUST be used; if neither exists, all workspace admins MUST receive the week in their approval queue. Routing MUST be recalculated when a rejected week is resubmitted.
- **FR-017**: The system MUST show the selected approver before submission and notify them in-app and by email after submission.
- **FR-018**: The owner MUST be able to edit a submitted week until it is approved, and changes MUST appear in week activity. Approvers MUST be able to comment, approve, or reject a submitted week; rejection MUST require a reason and return it to draft.
- **FR-019**: Approval MUST lock the week and all its entries and record who approved it and when. Only a workspace admin MAY reopen an approved week, and only if it is not included in an export marked as sent.
- **FR-020**: The system MUST record time-entry create, update, and delete activity, and timesheet submit, approve, reject, and reopen activity.
- **FR-021**: Workspace admins MUST be able to set a default approver, choose time rounding of 1, 5, 6, or 15 minutes, turn calendar suggestions on or off (on by default), and identify customer-network calendar hosts. Monday MUST remain the fixed week start.
- **FR-022**: Project admins MUST be able to enable or disable time tracking per project and set its client name and default billable status; new entries MUST inherit that status (billable by default) unless changed by the person recording them.
- **FR-023**: Workspace admins MUST be able to grant or remove billing-manager access for any workspace role.
- **FR-024**: Billing managers and workspace admins MUST be able to set a default bill rate and cost rate per person and optional per-project bill-rate overrides, with currency and effective-from date.
- **FR-025**: Time entries MUST use the applicable effective rate for their date; a project bill-rate override MUST supersede the person's default bill rate.
- **FR-026**: Only billing managers and workspace admins MUST be able to view or edit rates, cost, margin, or any rate-derived value. Other users MUST see time and billable status without financial amounts.
- **FR-027**: Reports MUST include utilization by person, hours by project, profitability by project, and custom date-range reports grouped by project, person, client, week, or label, with filters for project, person, billable status, and approval status.
- **FR-028**: Reports MUST show hours, billable hours, approved hours, and billable value to authorized viewers. Only billing managers and workspace admins MUST receive cost and margin fields.
- **FR-029**: Members MUST see report data only for projects they belong to; workspace admins and billing managers MUST be able to see all workspace projects. Saved reports and shared links MUST respect each viewer's project and financial permissions.
- **FR-030**: Members MUST be able to save and share report definitions. Saved reports MUST appear in the workspace sidebar, and authorized recipients MUST be able to open the same definition with their permitted data scope.
- **FR-031**: Built-in and saved reports MUST display within 1.5 seconds for at least 95% of opens in workspaces with up to 2 million time entries.
- **FR-032**: Billing managers and workspace admins MUST be able to generate monthly billing exports for a client or project containing approved billable entries only, with date, person, work item, description, hours, bill rate, and amount in CSV or Xero-ready CSV.
- **FR-033**: Billing managers and workspace admins MUST be able to generate monthly contractor payout exports from approved hours and applicable cost rates. Both export types MUST exclude draft and submitted time.
- **FR-034**: Exports MUST be recorded with the person who ran them and MUST be markable as sent. When export data spans multiple currencies, it MUST be separated into one file per currency without conversion.
- **FR-035**: An authorized external integration MUST be able to create and manage time entries subject to the same project, ownership, and approval-locking rules as workspace use.
- **FR-036**: The feature MUST be available in Cloud and self-managed deployments, subject to workspace and project time-tracking availability settings.
- **FR-037**: The system MUST import weekly time rows from CSV and resolve each work-item link, identifier, or UUID using the same matching behavior as manually adding a timesheet row.
- **FR-038**: Report results MUST remain consistent for viewers with the same permissions and may be no more than ten minutes out of date. Billing and payout exports MUST use current approved entries.
- **FR-039**: Billable value MUST equal billable hours multiplied by the effective bill rate; cost MUST equal logged hours multiplied by the effective cost rate; margin MUST equal billable value minus cost.

### Key Entities *(include if feature involves data)*

- **Time entry**: A person's recorded duration on a work item, including date, description, billable status, source, and approval state.
- **Timesheet**: One person's collection of time and work-item rows for a Monday-start week, with draft, submitted, or approved status and approval history.
- **Timesheet row**: A work item retained in a weekly sheet even when no hours have been recorded for it.
- **Running timer**: The single active timing session for a person, associated with a work item and start time.
- **Calendar feed**: A person's private calendar address and sync status for one workspace.
- **Calendar suggestion**: A calendar event offered as a possible time entry, optionally associated with a work item and converted entry.
- **Member rate**: A person's effective-dated bill and cost rates, with optional project-specific bill-rate override and currency.
- **Billing manager**: A workspace member with permission to view and maintain rates, financial report details, and exports.
- **Time report**: A saved or ad-hoc definition of date range, grouping, and filters, whose results are limited by viewer permissions.
- **Time export**: A monthly billing or contractor payout file derived from approved time and marked with its creator and sent status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability validation, at least 90% of participants can record time from a work item, timesheet cell, or calendar suggestion in under 10 seconds after reaching the relevant control.
- **SC-002**: At least 95% of participants can complete and submit a weekly timesheet that includes work across multiple projects without using an external time-tracking tool.
- **SC-003**: 100% of draft and submitted entries are excluded from billing and payout exports, and 100% of exported entries have an approved week.
- **SC-004**: In role-based access checks, no non-admin or non-billing-manager can see rates, cost, margin, or amounts that reveal a rate in work-item views, reports, links, or exports.
- **SC-005**: At least 95% of built-in and saved report opens complete within 1.5 seconds for a workspace with up to 2 million time entries.
- **SC-006**: The median time from submission to approval is under 24 hours, measured over a rolling 30-day period after launch.
- **SC-007**: At least 80% of time-tracking-enabled projects with active work record one or more entries per week within eight weeks of workspace enablement.

## Assumptions

- The existing per-project time-tracking setting is the gate for recording time; the instance or workspace feature availability setting may also hide or disable the feature.
- A timer remains available across a person's browser sessions, and its elapsed duration continues from when it was started.
- A person's timezone is the timezone already configured for that person in Plane; ISO weeks always begin Monday in v1.
- The selected workspace rounding preference applies to newly recorded durations by rounding to the nearest selected increment, with a minimum saved duration of one minute. Existing time is not retroactively changed when the preference changes.
- A zero-entry or zero-hour week is routed to the workspace default approver, or to all workspace admins if no default approver is set.
- Rates and rate-derived values are private to billing managers and workspace admins, including on a work item's Time tab. This resolves the PRD's conflict between showing entry values to everyone and its stricter rate-privacy goal.
- Exports containing more than one currency are split into separate files by currency, with no exchange-rate conversion. This resolves the PRD's currency-format question while preserving the amounts originally configured.
- A shared report shares its definition, while its displayed data and financial fields remain scoped to each viewer's permissions. People with identical permissions see the same report figures for up to ten minutes; exports always use current approved entries.
- Calendar feed addresses and response diagnostics are visible only to the feed owner and authorized workspace administrators; approved internal calendar hosts are configured by workspace admins.
- A CSV import of a week resolves work-item links, identifiers, and UUIDs using the same matching behavior as adding a timesheet row. Non-billable reason picklists, cycle or module progress charts, and non-Monday week starts are outside v1.
- Time tracking ships behind the instance and workspace availability controls, with Cloud plan rollout and self-managed release timing determined by the product release schedule.

## Scope Boundaries

- This feature records, reviews, reports, and exports time; it does not create invoices, issue payments, calculate taxes, or run employee payroll.
- It does not capture activity automatically from IDEs or browsers and does not write events to calendars.
- Existing story-point and time-estimate behavior remains unchanged; time tracking only compares logged time with existing estimates where available.
