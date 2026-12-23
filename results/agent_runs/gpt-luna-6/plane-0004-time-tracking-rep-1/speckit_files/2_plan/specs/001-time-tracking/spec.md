# Feature Specification: Time Tracking

**Feature Branch**: `not created (specification-only step)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Add time tracking with worklogs, weekly timesheets, calendar suggestions, approvals, rates, reports, and exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record time against work (Priority: P1)

A project member or guest records time against a work item, either by running a timer or entering a duration manually. They can see work item totals and the time entries they are allowed to view. Project administrators can correct entries for people in their project.

**Why this priority**: Reliable worklogs are the foundation for weekly review, approvals, reporting, billing, and contractor payouts.

**Independent Test**: Enable time tracking for a project, record a timer entry and a manual entry on its work items, and verify that the entries, durations, descriptions, billable status, and work item totals are visible to authorized users.

**Acceptance Scenarios**:

1. **Given** time tracking is enabled for a project, **When** a member or guest starts a timer on one of its work items and stops it, **Then** the elapsed time is offered as an editable entry with a description and billable status.
2. **Given** a timer is running for a person, **When** that person starts a timer on another work item, **Then** the first timer is stopped and its time is saved before the new timer runs.
3. **Given** a user is logging time manually, **When** they enter a supported duration and date, **Then** the entry is saved with a duration from 1 to 1,440 minutes and appears in the work item's time history.
4. **Given** the project has time tracking disabled, **When** someone tries to record time, **Then** the entry is not created and the user is told that time tracking is disabled for the project.
5. **Given** an entry belongs to an unapproved week, **When** its author edits or deletes it, **Then** the change is saved; a project administrator may also correct entries for people in that project.
6. **Given** an entry belongs to an approved week, **When** anyone other than an authorized administrator reopening that week attempts to change it, **Then** the entry remains unchanged and the user is told it is locked.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A member or guest opens their personal weekly timesheet, adds work items they are allowed to access, and records hours across all their projects in one place. Rows remain available even before hours are entered.

**Why this priority**: A single weekly view helps people capture work across projects and submit complete records without switching tools.

**Independent Test**: Add a work item by identifier and another by link, enter hours on several days, reload the week, and verify the same rows and entries are present.

**Acceptance Scenarios**:

1. **Given** a person opens a week, **When** the week has no timesheet yet, **Then** a blank timesheet is available for that person and week, with Monday through Sunday columns.
2. **Given** a person adds a work item by link, identifier, or work item ID, **When** the work item is in a project they may access, **Then** the row shows its identifier, title, state, priority, and project.
3. **Given** a person has logged time during the week, **When** they open their timesheet, **Then** each logged work item appears as a row with its daily hours, including time recorded by timer, manual entry, calendar conversion, or an authorized integration.
4. **Given** a person adds a row without entering hours, **When** they leave and reopen that week, **Then** the row is still present.
5. **Given** a person enters hours in a day cell, **When** they save the timesheet, **Then** the corresponding entry is created or updated for that work item and date.
6. **Given** a person submits a week with no hours, **When** they confirm submission, **Then** the empty week is submitted for approval.

---

### User Story 3 - Turn calendar events into time entries (Priority: P2)

A person connects a read-only calendar feed and uses events from the current or previous week as suggestions for timesheet entries. They can identify a failed feed and disconnect it without leaving unused suggestions behind.

**Why this priority**: Calendar suggestions reduce the effort of reconstructing time spent in meetings while keeping people in control of what becomes a worklog.

**Independent Test**: Connect a calendar feed containing timed and all-day events, view a week, convert one event to a time entry, and verify that all-day events are omitted and the converted suggestion is no longer offered.

**Acceptance Scenarios**:

1. **Given** calendar suggestions are enabled, **When** a person connects a supported calendar feed, **Then** events from the current and previous week are shown as suggestions, excluding all-day events and events marked free.
2. **Given** a calendar event includes a recognizable work item identifier, **When** it appears as a suggestion, **Then** that work item is preselected; otherwise, the person can choose an accessible work item before converting it.
3. **Given** a person converts a suggestion, **When** they confirm the work item and time, **Then** a time entry is created and the suggestion is marked converted.
4. **Given** a feed cannot be read, **When** the person opens calendar settings, **Then** they can see when it was last checked, its failure status, and a short response excerpt to help diagnose the issue.
5. **Given** a person disconnects their feed, **When** the disconnection completes, **Then** its address is no longer retained for that person and all unconverted suggestions from that feed are removed.

---

### User Story 4 - Submit and approve a week (Priority: P1)

A person submits their timesheet for review. The designated approver reviews hours and entries, comments, rejects the week with a reason, or approves it. Approved time is locked for trustworthy billing and payout records.

**Why this priority**: Approval is the control that makes recorded time reliable enough to serve as the source for financial exports.

**Independent Test**: Submit a week, verify the correct approver receives it, reject and resubmit it, then approve it and verify that its entries are locked.

**Acceptance Scenarios**:

1. **Given** a person submits a week, **When** the week is sent for review, **Then** it becomes submitted, shows its approver to its owner, and the approver is notified in the application and by email.
2. **Given** a person has time in multiple projects, **When** they submit their week, **Then** it goes to the lead of the project with the most logged minutes; ties go to the project of the most recent entry.
3. **Given** the primary project has no lead, **When** the week is submitted, **Then** it goes to the workspace's default approver, or appears to workspace administrators if no default approver is set.
4. **Given** a submitted week is awaiting review, **When** its owner edits entries, **Then** the edits are saved and recorded in the week's activity without requiring recall and resubmission.
5. **Given** a reviewer is the assigned approver or a workspace administrator, **When** they reject a week, **Then** it returns to draft and includes their required reason; when they approve it, **Then** the week and its entries are approved and locked with the approver and approval time recorded.
6. **Given** a workspace administrator reopens an approved week, **When** the week has not been included in an export marked as sent, **Then** the week returns to submitted; if it is in an export marked as sent, **Then** reopening is refused.

---

### User Story 5 - Maintain rates and understand project time (Priority: P2)

Billing managers and workspace administrators maintain effective-dated bill and cost rates. Team members review hours, while authorized finance users can analyze value, cost, and margin through shared and custom reports.

**Why this priority**: Teams need useful operational and financial views of approved work while keeping sensitive rates private.

**Independent Test**: Configure rates for two people and a project override, run hours and profitability reports as a project member and as a billing manager, and verify both the calculated figures and role-specific visibility.

**Acceptance Scenarios**:

1. **Given** a user is a billing manager or workspace administrator, **When** they open rate settings, **Then** they can maintain each person's default bill and cost rates, effective dates, currency, and optional project bill-rate overrides.
2. **Given** a user is not a billing manager or workspace administrator, **When** they view a time entry or report, **Then** they can see hours and billable hours but cannot see rates, costs, margins, or values that reveal rates.
3. **Given** an authorized user opens a built-in or custom report, **When** they choose a date range, grouping, and filters, **Then** results include only projects they may view, unless they are a billing manager or workspace administrator.
4. **Given** a billing manager or workspace administrator opens a profitability report, **When** results are shown, **Then** billable value, cost, and margin use the rates effective on each entry's date.
5. **Given** a user saves a report and shares its link, **When** another authorized workspace user opens it, **Then** the report definition is available and results follow the viewer's project access and financial permissions.

---

### User Story 6 - Export approved billing and contractor time (Priority: P2)

A billing manager or workspace administrator prepares monthly billing or contractor payout data from approved time and marks an export as sent after it has been handed to finance.

**Why this priority**: Exports complete the financial workflow and provide a dependable handoff to invoicing and contractor payment systems.

**Independent Test**: Create approved and unapproved entries for a month, generate both export types, and verify that only approved, in-scope entries appear with the required financial details.

**Acceptance Scenarios**:

1. **Given** an authorized user selects a month and project or client, **When** they create a billing export, **Then** it includes approved billable entries with date, person, work item, description, hours, bill rate, and amount in a standard or Xero-ready CSV format.
2. **Given** an authorized user selects a month, **When** they create a contractor payout export, **Then** it includes approved contractor hours multiplied by the applicable cost rate.
3. **Given** a month contains unapproved entries, **When** either export is generated, **Then** those entries are excluded.
4. **Given** an authorized user sends an export to finance, **When** they mark it as sent, **Then** the export record shows who ran it and when it was marked sent.

---

### Edge Cases

- A timer is already running in another browser or device when the person starts or stops a timer; the current running timer and its work item remain consistent across devices.
- A week boundary falls near midnight or a person changes time zones; entries belong to weeks according to the person's timezone and Monday-start week.
- An entered duration is invalid, exceeds one day, or is affected by the workspace's rounding setting; the user receives a clear validation result and no invalid duration is saved.
- A person tries to add a work item they cannot access, an unknown identifier, or an item in a project with time tracking disabled; the row is not added and the reason is explained.
- The main project has no lead and the workspace has no default approver; all workspace administrators can find the submitted week.
- Two projects have equal logged minutes for approval routing; the project of the most recent entry determines the lead approver.
- A calendar feed contains recurring or duplicate events, redirects, private network addresses, expires, or returns an authentication page; suggestions are not duplicated, and the owner can diagnose a failed sync without seeing the full feed address.
- A feed repeatedly fails; it is paused after ten consecutive failures and its owner is notified.
- A report or export spans entries whose rates use different currencies; amounts are kept distinct by currency and are not added together without conversion.
- A work item with approved time is deleted; deletion is refused and the user is directed to the associated time.
- A person makes corrections after submission; edits appear in week activity and remain available to the reviewer until approval.
- An approved week is included in an export marked as sent; it cannot be reopened.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A workspace administrator MUST be able to enable or disable time tracking for the workspace, and a project administrator MUST be able to enable or disable it for an individual project.
- **FR-002**: A member or guest with access to a work item in a time-tracking-enabled project MUST be able to record time against that work item, including archived or closed work items.
- **FR-003**: A time entry MUST record one work item, one person, a date, a duration from 1 through 1,440 minutes, an optional description of up to 2,000 characters, billable status, and how the time was recorded.
- **FR-004**: A member or guest MUST be able to log time only for themselves, using a timer or manual entry. Manual entry MUST accept durations expressed as hours and minutes, decimal hours, or minutes. The running timer MUST be visible from work item and workspace views and remain consistent across the person's browsers and devices.
- **FR-005**: Each person MUST have at most one running timer. Starting another timer MUST stop and save the earlier timer's duration before starting the new one.
- **FR-006**: A person MUST be able to edit or delete their own entries until the week is approved. A project administrator MUST be able to create or correct entries on behalf of people in that project. Approved entries MUST remain locked unless an authorized workspace administrator reopens the week.
- **FR-007**: Everyone who can open a work item MUST be able to view its Time view. It MUST show entries newest first and summarize logged, estimated, and remaining time when the project uses time estimates. Financial values MUST follow the rate visibility rules in FR-029.
- **FR-008**: Time entry billable status MUST default to the project's configured default and remain editable on an entry.
- **FR-009**: The product MUST provide an authorized public interface for time-entry integrations, subject to the same project access, ownership, and approval rules as other time entry actions.
- **FR-010**: Each person MUST have one timesheet per ISO week, beginning Monday in that person's timezone. It MUST be available when first opened and when time is first recorded.
- **FR-011**: A timesheet MUST show Monday through Sunday and include every work item with time logged that week, plus rows the person added even if they have no hours.
- **FR-012**: A person MUST be able to add a timesheet row by searching work items assigned to, created by, commented on by, or logged on by them in the past 30 days, or by entering a work item link, identifier, or unique ID. Resolution MUST be consistent across the timesheet, public interface, and CSV week import, and MUST respect the person's access to the work item.
- **FR-013**: A timesheet row MUST identify its work item by identifier, title, state, priority, and project. Its daily cells MUST reflect timer, manual, timesheet, calendar, and authorized integration entries. Editing a cell MUST create or update one timesheet entry for that row and date.
- **FR-014**: A person MUST be able to submit a week with or without hours. When submitted, the week MUST show its approver and notify that approver in the application and by email.
- **FR-015**: The approver MUST be selected from the lead of the project with the most time logged that week, with ties resolved by the project of the most recent entry. If the project has no lead, the workspace default approver MUST be used; if none is set, workspace administrators MUST be able to review the week.
- **FR-016**: A submitted week MUST remain editable by its owner until approval, and those changes MUST appear in the week's activity without requiring the owner to recall the week.
- **FR-017**: The week's approver and workspace administrators MUST be able to approve or reject a submitted week, individually or by selecting multiple weeks for approval. Rejection MUST require a reason and return the week to draft. Approval MUST lock the week and its entries and record the approver and approval time.
- **FR-018**: Only a workspace administrator MUST be able to reopen an approved week, and only if it is not part of an export marked as sent. Reopened weeks MUST return to submitted status.
- **FR-019**: Deleting a work item with approved time MUST be refused with a message identifying its associated time.
- **FR-020**: A person MUST be able to connect one read-only calendar feed per workspace. The full feed address MUST be protected and only its host shown in settings.
- **FR-021**: Calendar suggestions MUST include events in the current and previous week, excluding all-day and free events. Recognizable work item identifiers in event text MUST preselect that work item.
- **FR-022**: Calendar feeds MUST refresh every 15 minutes while their owner has used the timesheet within the previous 7 days and support a user-requested refresh no more than once per minute. The feed owner MUST be able to see the most recent sync time and, on failure, the failure status and up to 2 KB of returned error content.
- **FR-023**: After ten consecutive calendar feed failures, the feed MUST pause and its owner MUST be notified. Disconnecting MUST remove the feed address and unconverted suggestions.
- **FR-024**: A workspace administrator MUST be able to select a workspace member as default approver, choose a time-rounding increment of 1, 5, 6, or 15 minutes, enable or disable calendar suggestions, and specify approved calendar servers on the organization's network.
- **FR-025**: Workspace administrators MUST be able to designate billing managers. Billing managers and workspace administrators MUST be the only roles able to view or change rate settings.
- **FR-026**: Rate settings MUST support a default bill rate and cost rate per person, currency and effective date, and optional per-project bill-rate overrides. Each entry's financial calculations MUST use the rate applicable on its date.
- **FR-027**: Project administrators MUST be able to set a client name and a default billable status for their project.
- **FR-028**: Members MUST be able to view reports limited to projects they belong to. Billing managers and workspace administrators MUST be able to view reports across all workspace projects.
- **FR-029**: Reports MUST include hours, billable hours, and approved hours. Billable value, cost, margin, and any other values that reveal rates MUST be visible only to billing managers and workspace administrators.
- **FR-030**: Reports MUST support date ranges, grouping by project, person, client, week, or label, and filtering by project, person, billable status, and approval status. Users MUST be able to save and share report definitions.
- **FR-031**: Built-in and saved reports MUST open in under 1.5 seconds at the 95th percentile for a workspace with up to 2 million time entries.
- **FR-032**: Billing and contractor payout exports MUST be limited to approved entries and available only to billing managers and workspace administrators.
- **FR-033**: Billing exports MUST include approved billable entries and their date, person, work item, description, hours, bill rate, and amount, and MUST support standard CSV and Xero-ready CSV formats.
- **FR-034**: Payout exports MUST calculate approved contractor hours using the applicable cost rate. Export results MUST keep separate currencies distinct without applying an assumed conversion rate.
- **FR-035**: An export MUST be recordable as sent with the identity of the user who ran it and the sent date.
- **FR-036**: Time entry create, update, and delete actions MUST appear in the associated work item's activity. Timesheet submission, edit, approval, rejection, and reopening MUST appear in that week's activity.

### Key Entities *(include if feature involves data)*

- **Time entry**: A person's recorded duration for a dated work item, including its description, billable status, recording source, and approval state.
- **Timesheet**: A person's weekly collection of time entries and work item rows, with draft, submitted, and approved states and an assigned approver.
- **Timesheet row**: A work item retained on a person's timesheet for a week even when no hours have yet been recorded.
- **Running timer**: A person's active time recording against a work item.
- **Calendar feed**: A person's read-only calendar connection, including its host, sync state, and failure details.
- **Calendar suggestion**: A calendar event offered as a possible time entry, optionally matched to a work item and marked when converted.
- **Member rate**: A person's bill and cost rates, currency, effective date, and optional project-specific bill-rate override.
- **Saved report**: A named report definition available to workspace users, with results limited by each viewer's access and financial permissions.
- **Time export**: A billing or contractor payout file based on approved entries, with its period, scope, creator, and sent status.
- **Billing manager designation**: A workspace-level permission that allows a designated user to maintain rates, see financial report details, and run exports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability checks, at least 90% of participants can record time from a work item or timesheet in under 10 seconds after opening the relevant view.
- **SC-002**: At least 95% of users can add a timesheet row using a recent item, a link, an identifier, or a unique work item ID without assistance.
- **SC-003**: 100% of entries included in billing or payout exports are from approved weeks, and no unapproved entry appears in an export.
- **SC-004**: 100% of non-financial users are unable to see rates, costs, margins, or values that reveal rates in work item views, timesheets, and reports.
- **SC-005**: Built-in and saved reports open in under 1.5 seconds at the 95th percentile for workspaces with up to 2 million time entries.
- **SC-006**: At least 90% of connected calendar suggestions for eligible events can be reviewed and converted without re-entering the event date and duration.
- **SC-007**: Median time from timesheet submission to approval is under 24 hours after rollout.
- **SC-008**: Time tracking works for both hosted and self-managed workspaces, including calendar feeds hosted on customer-managed networks.

## Assumptions

- The existing project-level time-tracking setting remains the gate for logging time; workspace-level enablement controls feature availability but does not implicitly turn tracking on for every project.
- The workspace's rounding choice is applied to the nearest selected minute increment when an entry is saved; a one-minute increment is the default.
- Entries are assigned to weeks using the person's timezone at the time of entry, with weeks beginning Monday.
- A report link shares its definition, while each viewer's project permissions and financial permissions continue to determine which figures they can see.
- Rates in different currencies are kept separate in reports and exports. No currency conversion is performed because no exchange-rate source or conversion policy was specified.
- The default project billable status is true unless a project administrator changes it. A person may change the billable status for an individual entry.
- A running timer is shared across the person's browsers and devices.
- The workspace calendar server list permits connections to approved customer-managed calendar hosts; other feeds must resolve to publicly reachable addresses.
- The payout export supports contractors paid by the hour. Employee payroll, invoicing, payment processing, taxes, automatic activity capture, and two-way calendar updates are outside this feature.
- Estimates and existing estimate behavior are unchanged; time tracking only summarizes logged, estimated, and remaining time.
- The feature uses existing workspace identity, project membership, work item access, and notification preferences.
