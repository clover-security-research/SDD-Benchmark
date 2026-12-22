# Feature Specification: Time Tracking

**Feature Branch**: No branch configured

**Created**: 2026-12-08

**Status**: Draft

**Input**: Time Tracking — Worklogs, Timesheets & Billable Reports, WM-1820, PRD revision 5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

As a project member or guest, I can record time while I work or enter it afterward so that the hours stay with the work item.

**Why this priority**: Worklogs supply the hours used throughout the feature.

**Independent Test**: Use a time-enabled project with two work items and accounts for a guest, project admin and billing manager.

**Acceptance Scenarios**:

1. **Given** a guest can access an enabled project, **when** they manually log `1.5`, **then** their 90-minute entry appears in Time and contributes to the logged total (FR-001–004).
2. **Given** a timer is running on one item, **when** its owner starts another from a second browser, **then** Plane saves the first entry and shows the second as the sole running timer (FR-005).
3. **Given** tracking is disabled, **when** a desktop integration attempts to add time, **then** it receives the time-tracking-disabled error (FR-002, FR-006).

### User Story 2 - Fill a weekly timesheet (Priority: P1)

As a member or guest, I can enter hours across my projects in one place, including when migrating a week from another tool.

**Why this priority**: A weekly view lets people check their hours before submitting.

**Independent Test**: Open a fresh week with accessible work items in two projects and a preexisting manual entry.

**Acceptance Scenarios**:

1. **Given** an accessible work item, **when** I add it by link, identifier or UUID, **then** the same row shows its identifier, title, state, priority and project and survives a reload with no hours (FR-007–008).
2. **Given** a cell with a 30-minute manual entry, **when** I enter 60 minutes for the grid entry, **then** the cell totals 90 minutes and changing the grid entry later leaves the manual entry intact (FR-009).
3. **Given** a CSV week with an inaccessible item, **when** I import it, **then** I see a row-level error and the week stays unchanged (FR-010).

### User Story 3 - Submit and approve a week (Priority: P1)

As a contributor, I can correct a submitted week. As its approver, I can review and lock the version I checked.

**Why this priority**: Approval makes the week a reliable basis for billing and payouts.

**Independent Test**: Seed weeks with entries across two projects, a zero-hour week, and an approved week linked to a sent export.

**Acceptance Scenarios**:

1. **Given** a week with a lead on the project carrying the most minutes, **when** its author submits, **then** that lead receives in-app and email notifications and the author can still edit, with edits visible in activity (FR-011–012, FR-016).
2. **Given** submitted weeks reviewed by the approver, **when** one changes before bulk approval, **then** eligible unchanged weeks are approved and the changed week is identified for fresh review (FR-013–014).
3. **Given** an approved week, **when** an entry is changed or its work item deleted, **then** the operation is refused. When an admin reopens a week with no sent export, it returns to submitted and its entries become editable (FR-014–015).

### User Story 4 - Turn calendar events into entries (Priority: P2)

As a contributor, I can connect a calendar and log a meeting from a suggestion.

**Why this priority**: Suggestions reduce manual entry for meeting-heavy teams.

**Independent Test**: Connect a feed with a timed busy event naming an accessible work item, a free event and an all-day event. Simulate a failed read.

**Acceptance Scenarios**:

1. **Given** those events occur in a supported week, **when** the feed syncs, **then** only the timed busy event appears. Converting it twice produces one entry and prefills the accessible work item (FR-017–019).
2. **Given** a failed read, **when** I view Calendar, **then** I see the last successful sync time if available and a bounded, redacted diagnostic. Disconnect removes the connection and unconverted suggestions while preserving entries (FR-017, FR-020).

### User Story 5 - Review hours and profitability (Priority: P2)

As a project lead, I can share a report for my team's review. As a billing manager or workspace admin, I can see how those hours translate to revenue and cost.

**Why this priority**: Leads need operational totals and finance needs profitability, with distinct access rules.

**Independent Test**: Open the same saved report as two leads with different project memberships and as a billing manager, including after the report has already been opened.

**Acceptance Scenarios**:

1. **Given** the same report link, **when** viewers with identical access open it within its freshness window, **then** they see the same figures. Viewers with different access see only their permitted figures and fields (FR-022–024).
2. **Given** an effective-dated override and unpriced time, **when** finance views profitability, **then** the override applies on its effective date and unpriced time is identified without treating missing rates as zero (FR-021, FR-023).

### User Story 6 - Export monthly billing and payouts (Priority: P2)

As a billing manager or workspace admin, I can export approved time, reconcile it with finance, and mark a delivered file as sent.

**Why this priority**: Finance needs reproducible monthly records.

**Independent Test**: Export a month containing approved and open entries, two currencies, and both contractor and guest time.

**Acceptance Scenarios**:

1. **Given** eligible entries, **when** finance generates the files, **then** billing contains approved billable entries in scope and payout contains approved hours for designated contractors at the applicable cost rates, separated by currency (FR-025–026).
2. **Given** an export whose source week was reopened before dispatch, **when** finance tries to mark it sent, **then** the stale export is refused and finance can generate a fresh one (FR-027).

### Edge Cases

- Archived and closed work items accept time when their project is enabled. Disabling tracking prevents new time and preserves historical access and review.
- Duration limits apply to individual entries. A cell can total more than one entry, and zero in the grid removes only the grid entry. Date moves require both affected weeks to be unlocked.
- Empty weeks and weeks without a valid lead use fallback routing. A tied project with indistinguishable latest entries is resolved consistently.
- An inaccessible work-item reference yields a generic unavailable message, and calendar title matching respects the same project access.
- Approval and export dispatch can race with edits or reopening. Each action must leave a consistent, reviewable outcome without silently changing the hours approved or sent.
- Calendar retries, recurring events and redirects must preserve permissions and avoid duplicate suggestions or entries. An expired link or a login page produces a safe diagnostic.
- A report opened after access is revoked reflects current permissions even if a previous result remains within its freshness window.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — An entry MUST record work item, person, local date, 1–1,440 whole minutes, optional description up to 2,000 characters, billable status and source (timer, manual, timesheet, calendar or API). Manual entry MUST accept equivalent forms such as `1h 30m`, `1.5` and `90m`. The workspace's configured increment MUST apply consistently across entry paths.
- **FR-002** — Members and guests MUST be able to log their own time on accessible items in enabled projects, including closed and archived items. Project admins MUST also be able to log or edit time for eligible people in their projects. Disabled projects MUST reject new time with the time-tracking-disabled error.
- **FR-003** — Authors MUST be able to edit or delete their own entries in draft or submitted weeks. Every write path MUST honor project access and the approval lock, including changes to entry dates, bulk actions and timer stops.
- **FR-004** — Anyone who can open a work item MUST be able to view its Time tab when tracking is enabled or it has historical entries. It MUST show logged time, estimate and remaining time where applicable, and newest-first entries with author avatar, date, duration, description and billable status. Entry value MUST appear only to billing managers and workspace admins.
- **FR-005** — The work-item header MUST offer a timer and the workspace header MUST show the running item and elapsed time. One timer per person across browsers and workspaces MUST be enforced. Stopping opens a form with editable duration, optional description and the project's default billable setting. Starting another timer MUST save the prior timer with defaults first. If it cannot be saved, the user MUST receive a conflict they can resolve without losing elapsed time.
- **FR-006** — Public time-entry integrations MUST be able to list, create, edit and delete entries under equivalent access, privacy, validation and locking rules. A write to log time in a disabled project MUST return HTTP 400 with code `time_tracking_disabled`.
- **FR-007** — My timesheet MUST default to the person's current week, with Monday–Sunday columns and work-item rows spanning their workspace projects. Plane MUST create one timesheet per person, workspace and local ISO week on first open or first entry.
- **FR-008** — The grid MUST show items with entries and explicitly added rows, including empty rows after reload. Add row MUST search items the person was assigned, created, commented on or logged time on in the past 30 days, and accept accessible work-item links, identifiers and UUIDs. Results MUST show identifier, title, state, priority and project. Rows without entries MUST be removable.
- **FR-009** — A grid cell MUST display the sum of all sources and let the owner explicitly edit their single grid entry for that item and date. A grid edit MUST preserve the other source entries. The project billable default applies when creating a grid entry.
- **FR-010** — The grid, integrations and weekly CSV import MUST use equivalent work-item resolution within the current workspace. An owner MUST be able to import work item, date and duration into the selected unlocked week, with optional description and billable status, validation before changes, and row-level errors.
- **FR-011** — Before submission, Plane MUST show the proposed approver. It MUST choose the lead of the project with the most minutes, breaking ties by the most recent entry. If that lead is unavailable, or the week is empty, it MUST use the workspace default approver, then the workspace admin queue. Plane MUST retain the assigned approver through submitted edits and recalculate on resubmission after rejection.
- **FR-012** — Owners MUST be able to submit draft weeks, including zero-hour weeks, and continue editing while submitted. Submission MUST notify the assigned approver or fallback admins in-app and by email.
- **FR-013** — Approvals MUST show the caller's assigned submitted weeks, or all submitted weeks for workspace admins, with person, total and billable hours and entries grouped by project. Approvers and admins MUST be able to comment, reject with a reason back to draft, approve, and approve selected weeks with per-week outcomes. The queue MUST refresh after each action or batch.
- **FR-014** — Approval MUST verify that the submitted entries still match the reviewed version, atomically approve the week and entries, and record who approved and when. Approved entries MUST be immutable. Deleting a work item with approved time MUST be refused with a reference to that time.
- **FR-015** — Only a workspace admin MUST be able to reopen an approved week, and only if no sent export contains any of its entries. Reopening MUST return the week to submitted and restore entries to open.
- **FR-016** — Work-item activity MUST show entry creation, edits and deletions. Week activity MUST show submit, post-submit edits, comments, approval, rejection with reason and reopen. Activity MUST respect project and financial visibility rules.
- **FR-017** — Each eligible person MUST be able to connect one read-only ICS feed per workspace, including published Google, Outlook, iCloud, Nextcloud, SOGo and on-premises Exchange feeds. Plane MUST protect the address in storage and show only its host after saving. Disconnect MUST remove the address and unconverted suggestions.
- **FR-018** — While a person's timesheet has been opened in the past seven days, Plane MUST sync every 15 minutes. Sync now MUST be limited to one request per minute. Feed reads MUST enforce a 20-second timeout, 5 MB response cap and at most five redirects. Each destination MUST be public or explicitly permitted by that workspace's calendar server settings, including on redirects. Private calendars MUST be reachable from the deployment and access MUST remain scoped to the configured calendar destinations.
- **FR-019** — Calendar MUST suggest timed events in the person's current and preceding ISO weeks, excluding free and all-day events. A suggestion MUST prefill a uniquely matched accessible item from its title or description, or allow the person to pick one. Conversion MUST create one dated entry from the event duration and survive retries without duplicates. Syncing recurring events MUST distinguish occurrences.
- **FR-020** — Calendar MUST show the last successful sync and, after failure, the HTTP status or error name with up to the first 2 KB of safely displayed, redacted response or error text. Plane MUST suppress secrets and unsafe content. After ten consecutive failures, Plane MUST pause automatic sync and notify the owner. A successful manual retry MUST resume sync.
- **FR-021** — Billing managers and workspace admins MUST be able to view and edit a rate card with each person's default bill and cost rates, currencies, effective dates and optional project bill-rate overrides. Calculations MUST use the applicable rates on the entry date. Admins MUST be able to grant or revoke the billing manager flag for any workspace role.
- **FR-022** — Reports MUST provide utilization by person, hours by project, profitability by project, and custom results by date range. Custom reports MUST support grouping by project, person, client, week or label and filtering by project, person, billable status or approval status. Workspace users MUST be able to save a named definition visible in the workspace sidebar and copy its link.
- **FR-023** — Report hours MUST be limited to projects the viewer belongs to, with workspace-wide access for billing managers and workspace admins. Reports MUST show hours, billable hours and approved hours. Only billing managers and workspace admins MUST see rates or rate-derived amounts, including Value, Cost and Margin, in any feature surface. Value uses billable hours and bill rate, Cost uses all hours and cost rate, and Margin is Value less Cost. Mixed currencies MUST be shown separately.
- **FR-024** — Built-in and saved reports MUST meet SC-002. Repeated opens of a report with the same definition and effective access MUST share figures within a freshness window of no more than ten minutes. Changes to viewer access or report definition MUST take effect immediately. Exports MUST use current data.
- **FR-025** — Billing managers and workspace admins MUST be able to export approved billable entries for a selected client or project and calendar month as CSV or Xero-ready CSV, including date, person, work item, description, hours, bill rate and amount. Currency MUST be explicit.
- **FR-026** — Billing managers and workspace admins MUST be able to export approved hours per designated hourly contractor for a calendar month, including nonbillable hours, valued at the cost rate effective on each entry date. Payout CSVs MUST be separated by currency. Missing required rates MUST block generation with an actionable error.
- **FR-027** — Exports MUST record creator, period, scope and included approved entries and make the completed file available to authorized finance users, with email notification when ready. Authorized finance users MUST be able to mark an export sent only if its source approvals and exported values are still current. Marking sent and reopening MUST enforce the same lock consistently.
- **FR-028** — Instance admins MUST have a time-tracking feature flag. Workspace admins MUST be able to configure a default approver, rounding increments of 1, 5, 6 or 15 minutes, calendar suggestions defaulting on, and permitted on-network calendar hosts or address ranges. Project admins MUST be able to configure the existing project toggle, client name and default billable status (on by default).
- **FR-029** — Plane MUST measure weekly enabled-project adoption, entries per active user and source share, median approval time, rejection and reopen counts, connected feeds, suggestions shown and converted, calendar failures by status, report p50/p95 latency, and reuse of recent report results.

### Key Entities

- **Time entry** — A person's dated duration on a work item, with description, billable status, source and approval state.
- **Timesheet and row** — The person's workspace week, its work items, approval routing and lifecycle, including rows with no entries.
- **Running timer** — The person's active work item and start time.
- **Calendar feed and suggestion** — A private read-only connection with sync state and an event occurrence that can become a time entry.
- **Member rate** — Effective-dated bill and cost rates in a currency, with optional project-specific bill rates.
- **Membership and settings** — Existing roles and project lead assignments, billing manager and contractor designations, workspace preferences and project billing defaults.
- **Saved report** — A shared name and definition whose results depend on the viewer's access.
- **Export** — A finance file with period, scope, included entries, creator and sent status.
- **Activity** — A dated record of changes or comments on an entry or timesheet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In usability testing with representative members and guests, at least 90% of attempts successfully save a routine entry in under 10 seconds from each ready-to-use surface: work item, grid and a suggestion with a matched item. Elapsed work time and initial calendar setup are excluded.
- **SC-002** — Built-in and saved reports open with visible results in under 1.5 seconds at p95 for workspaces with up to two million entries, including a Monday review with 60 concurrent viewers of the same saved report.
- **SC-003** — Across a pilot month, median elapsed time from submission to approval is under 24 hours. At least 90% of pilot participants can correct and resubmit a rejected week or correct a submitted week on the first attempt in a guided task with no facilitator intervention.
- **SC-004** — In reconciliation scenarios, 100% of exported lines derive from eligible approved entries and match date-effective rates and currency totals. No rate or rate-derived value appears to a viewer without financial access in permission scenarios.
- **SC-005** — More than 80% of Monday report opens reuse a recent result within the permitted freshness window during the pilot.
- **SC-006** — Design partners can complete worklog, weekly approval, calendar conversion, reporting and export journeys on Cloud and self-managed 1.14, with at least one successful private-network calendar connection on self-managed.

## Assumptions

- V1 uses Monday-start weeks and the person's configured timezone, falling back to UTC. Entry dates already recorded stay fixed. Export periods use entry dates and calendar months. Rounding defaults to one minute, uses the nearest increment with ties up, and clamps positive durations to at least one increment. Grid zero remains an explicit removal.
- Timer state follows the person across browsers. If concurrent starts both succeed, the last accepted start is the sole running timer and the prior one is saved. When recording is blocked, the pending duration remains available for correction or explicit discard. Timers crossing midnight use their start date in the author's timezone.
- Submitted edits retain routing but invalidate an approval based on the old contents. A lead who cannot act, including the timesheet author, is skipped in favor of the configured fallback. An ineligible fallback likewise routes to admins. A final routing tie uses a stable project order. A routed approver may review hour-level details for the full week, including entries outside their projects, with restricted work-item details hidden unless they can open the item.
- The privacy goal governs both the Time tab and all report types. Shared report definitions are workspace-visible, and their figures agree for viewers with equivalent access. Utilization in v1 shows tracked and billable hours by person and the billable share of tracked time. There is no capacity denominator supplied by the PRD.
- Workspace admins designate hourly contractors explicitly. Guest status alone does not determine payout eligibility. Payout files use one currency per file with no conversion. Billing exports also separate currencies into distinct files when needed. Reports flag missing rates and incomplete financial totals. Both export types refuse generation when any included line lacks a required rate. A line marked nonbillable has zero billable value.
- Weekly CSV import is owner-only and all-or-nothing. It creates or updates the grid entry keyed by work item and date, rejects duplicate keys within a file and preserves other source entries. Access to historical time follows current work-item permissions.
- Calendar diagnostics retain only the permitted excerpt and may omit the excerpt entirely if it cannot be safely redacted. Calendar events crossing midnight use the local start date and full elapsed duration within entry limits. Disabling calendar suggestions suspends sync and conversion until re-enabled.
- V1 excludes nonbillable reason codes, alternate week starts, cycle and module chart changes, invoicing, payments, tax handling, employee payroll, activity-based time capture, estimate changes and calendar writes.
- The feature uses existing workspace and project memberships, project leads, work-item access, estimates, notifications and the project time-tracking toggle. Cloud rollout follows plan eligibility, with dogfood on 2027-01-25, design-partner beta on 2027-02-22 and GA on 2027-04-12. The instance flag defaults on for self-managed 1.14. The usability thresholds are specification targets where the PRD gave no pass rate.
